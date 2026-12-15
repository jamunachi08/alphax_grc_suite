# Copyright (c) 2026, Neotec Integrated Solutions
"""Audit committee pack from live data, GIAS Domain III oversight tracking and committee actions."""

import json

import frappe
from frappe import _
from frappe.utils import add_days, add_months, add_years, cint, date_diff, escape_html, getdate, now_datetime, nowdate

from alphax_grc_suite.internal_audit import CAE_ROLES, require
from alphax_grc_suite.internal_audit import settings as S

OPEN_F = ["not in", ["Closed", "Risk Accepted"]]


def _since(doc):
	prev = frappe.db.get_value("GRC Audit Committee Meeting", {"meeting_date": ["<", doc.meeting_date], "name": ["!=", doc.name]},
		["name", "meeting_date", "pack_snapshot"], as_dict=True, order_by="meeting_date desc")
	return prev, (prev.meeting_date if prev else add_days(doc.meeting_date, -92))


def figures(doc):
	prev, since = _since(doc)
	year = getdate(doc.meeting_date).year
	items = frappe.get_all("GRC Audit Plan Item", filters={"parenttype": "GRC Audit Plan", "plan_year_item": year,
		"item_status": ["!=", "Cancelled"]}, pluck="item_status")
	done = sum(1 for s in items if s == "Completed")
	audit_src = {"source_type": "Audit"}
	f = {
		"plan_items": len(items), "plan_completed": done,
		"plan_completion_pct": round(done / len(items) * 100, 1) if items else 0,
		"reports_issued": frappe.db.count("GRC Audit Report", {"status": "Issued", "issued_on": ["between", [since, doc.meeting_date]]}),
		"open_findings": frappe.db.count("GRC Finding", dict(audit_src, status=OPEN_F)) + frappe.db.count("GRC Finding",
			{"engagement": ["is", "set"], "source_type": ["!=", "Audit"], "status": OPEN_F}),
		"critical_high_open": frappe.db.count("GRC Finding", {"severity": ["in", ["Critical", "High"]], "status": OPEN_F, "engagement": ["is", "set"]}),
		"overdue_actions": frappe.db.count("GRC Action", {"reference_doctype": "GRC Finding", "status": ["not in", ["Closed", "Cancelled"]], "due_date": ["<", nowdate()]}),
		"monitoring_alerts": frappe.db.count("GRC Monitoring Alert", {"classification": "New Issue", "raised_on": [">=", since]}),
		"accepted_escalated": frappe.db.count("GRC Finding", {"accepted_risk_escalated": 1, "modified": [">=", since]}),
	}
	themes = frappe.db.sql("""select coalesce(nullif(theme, ''), root_cause_category, 'Unthemed') t, count(*) n,
		sum(repeat_finding) r from `tabGRC Finding` where engagement is not null and engagement != '' and status not in ('Closed')
		group by t order by n desc limit 6""", as_dict=True)
	f["themes"] = [dict(t) for t in themes]
	f["overdue_list"] = frappe.get_all("GRC Action", filters={"reference_doctype": "GRC Finding", "status": ["not in", ["Closed", "Cancelled"]],
		"due_date": ["<", nowdate()]}, fields=["name", "title", "action_owner", "due_date", "reference_name", "extension_count"],
		order_by="due_date asc", limit=10)
	f["reports"] = frappe.get_all("GRC Audit Report", filters={"status": "Issued", "issued_on": ["between", [since, doc.meeting_date]]},
		fields=["name", "title", "overall_rating", "critical_count", "high_count"], limit=20)
	f["oversight"] = oversight_due(doc.meeting_date)
	f["previous"] = json.loads(prev.pack_snapshot) if prev and prev.pack_snapshot else None
	f["previous_meeting"] = prev.name if prev else None
	return f


def oversight_due(on_date=None):
	horizon = add_days(on_date or nowdate(), 120)
	return frappe.get_all("GRC Board Oversight Item", filters={"next_due_on": ["<=", horizon]},
		fields=["name", "title", "next_due_on", "status", "gias_standard"], order_by="next_due_on asc")


def _cmp(label, now, before, worse_if_up=True):
	if before is None:
		return f"<li>{label}: {now}</li>"
	delta = now - before
	arrow = "▲" if delta > 0 else ("▼" if delta < 0 else "■")
	tone = "worse" if (delta > 0) == worse_if_up and delta else ("better" if delta else "unchanged")
	return f"<li>{label}: {now} ({arrow} {abs(delta)} since last meeting, {tone})</li>"


@frappe.whitelist()
def build_pack(meeting):
	doc = frappe.get_doc("GRC Audit Committee Meeting", meeting)
	doc.check_permission("write")
	f = figures(doc)
	p = f.get("previous") or {}
	doc.plan_completion_pct, doc.reports_issued, doc.open_findings = f["plan_completion_pct"], f["reports_issued"], f["open_findings"]
	doc.overdue_actions, doc.critical_high_open, doc.monitoring_alerts = f["overdue_actions"], f["critical_high_open"], f["monitoring_alerts"]
	rows = "".join(f"<tr><td>{escape_html(r.name)}</td><td>{escape_html(r.title or '')}</td><td>{escape_html(r.overall_rating or '')}</td>"
		f"<td>{cint(r.critical_count)}/{cint(r.high_count)}</td></tr>" for r in f["reports"]) or "<tr><td colspan=4>-</td></tr>"
	themes = "".join(f"<li>{escape_html(t['t'])}: {t['n']} open ({cint(t['r'])} repeat)</li>" for t in f["themes"]) or "<li>-</li>"
	overdue = "".join(f"<tr><td>{escape_html(a.title or a.name)}</td><td>{escape_html(a.action_owner or '')}</td><td>{a.due_date}</td>"
		f"<td>{date_diff(nowdate(), a.due_date)}</td><td>{cint(a.extension_count)}</td></tr>" for a in f["overdue_list"]) or "<tr><td colspan=5>-</td></tr>"
	obl = "".join(f"<li>{escape_html(o.title)}: due {o.next_due_on} ({o.status})</li>" for o in f["oversight"]) or "<li>-</li>"
	doc.pack_body = (f"<h3>{_('1. Audit plan progress')}</h3><p>{f['plan_completed']} of {f['plan_items']} planned audits completed ({f['plan_completion_pct']}%).</p>"
		f"<h3>{_('2. Reports issued since the last meeting')}</h3><table class='table table-bordered'><tr><th>Report</th><th>Title</th><th>Conclusion</th><th>Critical/High</th></tr>{rows}</table>"
		f"<h3>{_('3. Open issues and overdue actions')}</h3><p>{f['open_findings']} open audit findings, {f['critical_high_open']} rated critical or high; {f['overdue_actions']} overdue actions.</p>"
		f"<table class='table table-bordered'><tr><th>Action</th><th>Owner</th><th>Due</th><th>Days overdue</th><th>Extensions</th></tr>{overdue}</table>"
		f"<h3>{_('4. Thematic risks')}</h3><ul>{themes}</ul>"
		f"<h3>{_('5. Continuous monitoring')}</h3><p>{f['monitoring_alerts']} alerts investigated and classified as new issues since the last meeting.</p>"
		f"<h3>{_('6. Board oversight items due (GIAS Domain III)')}</h3><ul>{obl}</ul>")
	doc.quarter_comparison = "<ul>" + _cmp(_("Open findings"), f["open_findings"], p.get("open_findings")) \
		+ _cmp(_("Critical/high open"), f["critical_high_open"], p.get("critical_high_open")) \
		+ _cmp(_("Overdue actions"), f["overdue_actions"], p.get("overdue_actions")) \
		+ _cmp(_("Plan completion %"), f["plan_completion_pct"], p.get("plan_completion_pct"), worse_if_up=False) + "</ul>"
	doc.oversight_due = "\n".join(f"{o.title} - {o.next_due_on} ({o.status})" for o in f["oversight"]) or None
	snap = {k: v for k, v in f.items() if k not in ("previous", "overdue_list", "reports", "oversight")}
	doc.pack_snapshot = json.dumps(snap, default=str)
	if doc.status == "Planned":
		doc.status = "Pack in Preparation"
	doc.flags.pack_build = True
	doc.save()
	return snap


def validate(doc):
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if before and before.status != doc.status:
		if doc.status == "Pack Approved" and not doc.flags.pack_approval:
			frappe.throw(_("Use Approve Pack: nothing reaches the committee unsigned."))
		if doc.status in ("Held", "Minutes Approved") and not doc.pack_approved_on:
			frappe.throw(_("The pack has not been approved by the CAE."))


@frappe.whitelist()
def approve_pack(meeting):
	require(CAE_ROLES, _("approve the committee pack"))
	doc = frappe.get_doc("GRC Audit Committee Meeting", meeting)
	if not doc.pack_body:
		frappe.throw(_("Build the pack first."))
	doc.flags.pack_approval = True
	doc.status = "Pack Approved"
	doc.pack_approved_by, doc.pack_approved_on = frappe.session.user, now_datetime()
	doc.save(ignore_permissions=True)
	return doc.status


@frappe.whitelist()
def create_actions(meeting):
	doc = frappe.get_doc("GRC Audit Committee Meeting", meeting)
	doc.check_permission("write")
	made = 0
	for r in doc.decisions:
		if r.item_type != "Action" or r.action:
			continue
		a = frappe.get_doc({"doctype": "GRC Action", "title": (r.description or "")[:140], "reference_doctype": doc.doctype,
			"reference_name": doc.name, "action_type": "Improvement", "action_owner": r.owner_user, "due_date": r.due_date,
			"description": r.description, "priority": "Medium"}).insert(ignore_permissions=True)
		r.action = a.name
		made += 1
	doc.save()
	return made


NEXT = {"Quarterly": lambda d: add_months(d, 3), "Annually": lambda d: add_years(d, 1), "Every 2 Years": lambda d: add_years(d, 2),
	"Every 5 Years": lambda d: add_years(d, 5)}


def oversight_validate(doc):
	if doc.last_done_on and doc.frequency in NEXT:
		before = doc.get_doc_before_save() if not doc.is_new() else None
		if not doc.next_due_on or (before and before.last_done_on != doc.last_done_on):
			doc.next_due_on = NEXT[doc.frequency](doc.last_done_on)
	doc.status = oversight_status(doc.next_due_on, doc.last_done_on)


def oversight_status(next_due, last_done):
	if not next_due:
		return "Current" if last_done else "Not Started"
	days = date_diff(next_due, nowdate())
	if days < 0:
		return "Overdue"
	if days <= cint(S.get("ia_due_soon_days")):
		return "Due Soon"
	return "Current"


def refresh_oversight():
	for o in frappe.get_all("GRC Board Oversight Item", fields=["name", "next_due_on", "last_done_on", "status"]):
		st = oversight_status(o.next_due_on, o.last_done_on)
		if st != o.status:
			frappe.db.set_value("GRC Board Oversight Item", o.name, "status", st, update_modified=False)
