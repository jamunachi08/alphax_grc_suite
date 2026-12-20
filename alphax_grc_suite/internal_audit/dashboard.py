# Copyright (c) 2026, Neotec Integrated Solutions
"""Internal audit dashboard for the Chief Audit Executive: plan delivery, universe coverage, findings, follow-up,
continuous monitoring and quality, for one plan year. Read-only; every number links to the records behind it."""

from collections import Counter

import frappe
from frappe import _
from frappe.utils import add_months, cint, date_diff, flt, get_first_day, getdate, nowdate

SEVERITIES = ["Critical", "High", "Medium", "Low", "Observation"]
OPEN_FINDING = ["not in", ["Closed", "Risk Accepted", "Cancelled"]]
OPEN_ACTION = ["in", ["Open", "In Progress", "Pending Verification"]]


def _can_read():
	for dt in ("GRC Audit Engagement", "GRC Finding"):
		frappe.has_permission(dt, "read", throw=True)


def _year_engagements(year):
	start, end = f"{year}-01-01", f"{year}-12-31"
	plans = frappe.get_all("GRC Audit Plan", filters={"plan_year": year}, pluck="name") if frappe.get_meta("GRC Audit Plan").has_field("plan_year") else []
	by_plan = frappe.get_all("GRC Audit Engagement", filters={"audit_plan": ["in", plans]}, pluck="name") if plans else []
	by_date = frappe.get_all("GRC Audit Engagement", filters={"start_date": ["between", [start, end]]}, pluck="name")
	names = sorted(set(by_plan) | set(by_date))
	return plans, names


@frappe.whitelist()
def get(year=None):
	_can_read()
	year = cint(year) or getdate(nowdate()).year
	today = getdate(nowdate())
	plans, eng_names = _year_engagements(year)

	# ---- plan delivery
	engs = frappe.get_all("GRC Audit Engagement", filters={"name": ["in", eng_names or [""]]},
		fields=["name", "title", "status", "auditable_entity", "lead_auditor", "start_date", "end_date", "procedures_total", "procedures_done",
			"budget_hours", "actual_hours", "budget_used_pct", "over_budget", "open_findings", "qa_score", "opinion"], order_by="start_date asc")
	status = Counter(e.status for e in engs)
	plan_items = frappe.db.count("GRC Audit Plan Item", {"parent": ["in", plans]}) if plans else 0
	planned = max(plan_items, len(engs))
	done = sum(1 for e in engs if e.status in ("Follow-up", "Closed"))
	late = [e for e in engs if e.end_date and getdate(e.end_date) < today and e.status not in ("Follow-up", "Closed")]
	plan_rows = frappe.get_all("GRC Audit Plan", filters={"name": ["in", plans or [""]]},
		fields=["name", "title", "status", "utilisation_pct", "entities_in_universe", "entities_planned", "high_risk_uncovered"])
	hours_budget = sum(flt(e.budget_hours) for e in engs)
	hours_actual = sum(flt(e.actual_hours) for e in engs)
	active = [dict(e, progress=round(cint(e.procedures_done) * 100 / cint(e.procedures_total)) if cint(e.procedures_total) else 0,
		late=bool(e.end_date and getdate(e.end_date) < today)) for e in engs if e.status in ("Planning", "Fieldwork", "Reporting")]

	# ---- universe
	ents = frappe.get_all("GRC Auditable Entity", filters={"status": ["!=", "Inactive"], "is_group": 0},
		fields=["name", "entity_name", "residual_rating", "next_audit_due", "rerate_required", "last_audited_on"])
	high = [e for e in ents if e.residual_rating in ("Critical", "High")]
	overdue_ents = [e for e in ents if e.next_audit_due and getdate(e.next_audit_due) < today]
	covered = {e.auditable_entity for e in engs if e.auditable_entity}
	high_uncovered = [e for e in high if e.name not in covered and not (e.last_audited_on and date_diff(today, e.last_audited_on) <= 365)]

	# ---- findings (confirmed only)
	fnd = frappe.get_all("GRC Finding", filters={"is_draft_observation": 0, "status": OPEN_FINDING},
		fields=["name", "title", "severity", "status", "is_overdue", "repeat_finding", "theme", "engagement", "due_date", "finding_owner"])
	sev = Counter(f.severity for f in fnd)
	themes = Counter(f.theme for f in fnd if f.theme).most_common(6)
	drafts = frappe.get_all("GRC Finding", filters={"is_draft_observation": 1, "status": OPEN_FINDING},
		fields=["name", "title", "severity", "source_doctype", "source_name", "engagement", "draft_origin", "creation"], order_by="creation desc", limit=8)
	draft_count = frappe.db.count("GRC Finding", {"is_draft_observation": 1, "status": OPEN_FINDING})

	# ---- follow-up
	acts = frappe.get_all("GRC Action", filters={"reference_doctype": "GRC Finding", "status": OPEN_ACTION},
		fields=["name", "title", "status", "priority", "action_owner", "due_date", "reference_name", "extension_count"])
	aging = {"1-30": 0, "31-60": 0, "61-90": 0, ">90": 0}
	overdue = []
	for a in acts:
		if a.due_date and getdate(a.due_date) < today and a.status != "Pending Verification":
			d = date_diff(today, a.due_date)
			aging["1-30" if d <= 30 else "31-60" if d <= 60 else "61-90" if d <= 90 else ">90"] += 1
			overdue.append(dict(a, days_overdue=d))
	overdue.sort(key=lambda a: -a["days_overdue"])
	closed = frappe.get_all("GRC Action", filters={"reference_doctype": "GRC Finding", "status": "Closed",
		"closed_on": [">=", add_months(today, -12)]}, fields=["creation", "closed_on", "original_due_date", "due_date"])
	days = [date_diff(c.closed_on, c.creation) for c in closed if c.closed_on]
	on_time = [c for c in closed if c.closed_on and getdate(c.closed_on) <= getdate(c.original_due_date or c.due_date or c.closed_on)]

	# ---- trend: findings raised and closed per month, last 12 months
	months = [get_first_day(add_months(today, -i)) for i in range(11, -1, -1)]
	raised = frappe.get_all("GRC Finding", filters={"is_draft_observation": 0, "creation": [">=", months[0]]}, pluck="creation")
	closed_f = frappe.get_all("GRC Finding", filters={"closed_on": [">=", months[0]]}, pluck="closed_on")
	key = lambda d: getdate(d).strftime("%Y-%m")
	r_c, c_c = Counter(key(d) for d in raised), Counter(key(d) for d in closed_f if d)
	trend = {"labels": [m.strftime("%b %y") for m in months], "raised": [r_c.get(m.strftime("%Y-%m"), 0) for m in months],
		"closed": [c_c.get(m.strftime("%Y-%m"), 0) for m in months]}

	# ---- continuous monitoring
	alerts = frappe.get_all("GRC Monitoring Alert", filters={"status": ["in", ["New", "Investigating"]]}, fields=["severity", "status"])
	analytics = frappe.get_all("GRC Audit Analytic", filters={"frequency": ["!=", "Manual"]}, fields=["name", "exception_count", "last_run_on"])

	# ---- quality
	qa = [flt(e.qa_score) for e in engs if flt(e.qa_score)]

	return {
		"year": year,
		"plan": {"plans": plan_rows, "planned": planned, "done": done, "pct": round(done * 100 / planned) if planned else 0,
			"status": {s: status.get(s, 0) for s in ("Planning", "Fieldwork", "Reporting", "Follow-up", "Closed")},
			"late": len(late), "hours_budget": hours_budget, "hours_actual": hours_actual},
		"active": active[:12],
		"universe": {"entities": len(ents), "high": len(high), "overdue": len(overdue_ents), "rerate": sum(1 for e in ents if cint(e.rerate_required)),
			"high_uncovered": [{"name": e.name, "entity_name": e.entity_name, "residual_rating": e.residual_rating} for e in high_uncovered[:8]],
			"high_uncovered_count": len(high_uncovered)},
		"findings": {"open": len(fnd), "by_severity": {s: sev.get(s, 0) for s in SEVERITIES}, "repeat": sum(1 for f in fnd if cint(f.repeat_finding)),
			"overdue": sum(1 for f in fnd if cint(f.is_overdue)), "themes": [{"theme": t, "count": n} for t, n in themes],
			"drafts": drafts, "draft_count": draft_count},
		"followup": {"open": len(acts), "overdue": len(overdue), "pending_verification": sum(1 for a in acts if a.status == "Pending Verification"),
			"aging": aging, "worst": overdue[:8], "avg_days_to_close": round(sum(days) / len(days)) if days else None,
			"on_time_pct": round(len(on_time) * 100 / len(closed)) if closed else None, "closed_12m": len(closed),
			"extended": sum(1 for a in acts if cint(a.extension_count))},
		"trend": trend,
		"monitoring": {"alerts": len(alerts), "critical_high": sum(1 for a in alerts if a.severity in ("Critical", "High")),
			"new": sum(1 for a in alerts if a.status == "New"), "scheduled_analytics": len(analytics),
			"with_exceptions": sum(1 for a in analytics if cint(a.exception_count))},
		"quality": {"avg_qa": round(sum(qa) / len(qa), 1) if qa else None, "reviewed": len(qa)},
	}


@frappe.whitelist()
def brief(year=None, lang="en"):
	"""AI briefing for the CAE from the dashboard figures (a draft; logged like every AI output)."""
	from alphax_grc_suite.ai import gateway

	data = get(year)
	slim = {k: v for k, v in data.items() if k not in ("active",)}
	slim["active_engagements"] = [{k: e.get(k) for k in ("name", "title", "status", "progress", "late", "budget_used_pct")} for e in data["active"]]
	if not gateway.is_enabled():
		frappe.throw(_("AI is not set up. Add an AI provider in GRC Settings."))
	out = gateway.run_skill("ia_dashboard_brief", {"dashboard": frappe.as_json(slim)}, lang=lang)
	return out
