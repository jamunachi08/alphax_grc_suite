# Copyright (c) 2026, Neotec Integrated Solutions
"""Audit universe: evidence-based entity scoring, rotation and history."""

import frappe
from frappe import _
from frappe.utils import add_months, cint, flt, getdate, nowdate, today

from alphax_grc_suite.internal_audit import settings as S

RELIANCE = {"Strong": 0.4, "Adequate": 0.2, "Weak": 0.0, "Unknown": 0.0}


def band(score):
	score = flt(score)
	if score >= 75:
		return "Critical"
	if score >= 55:
		return "High"
	if score >= 35:
		return "Medium"
	return "Low" if score > 0 else ""


def score_entity(doc):
	rated, gaps, confs = [], [], []
	for r in doc.risk_factors:
		r.rating = cint(r.rating)
		if r.rating and not 1 <= r.rating <= 5:
			frappe.throw(_("Row {0}: rating must be between 1 and 5.").format(r.idx))
		if r.rating_source == "AI Suggested - Overridden" and not (r.override_reason or "").strip():
			frappe.throw(_("Row {0}: give a reason when overriding the AI-suggested rating.").format(r.idx))
		if not r.weight:
			r.weight = flt(frappe.db.get_value("GRC Audit Risk Factor", r.risk_factor, "weight")) or 1
		if not r.rating:
			gaps.append(f"{r.risk_factor}: not rated")
			continue
		if not (r.evidence or "").strip():
			gaps.append(f"{r.risk_factor}: no evidence cited")
		rated.append(r)
		confs.append(r.confidence or "Medium")
	if rated:
		wsum = sum(flt(r.weight) for r in rated) or 1
		avg = sum(flt(r.weight) * r.rating for r in rated) / wsum
		doc.inherent_score = round((avg - 1) / 4 * 100, 1)
	else:
		doc.inherent_score = 0
	doc.residual_score = round(flt(doc.inherent_score) * (1 - RELIANCE.get(doc.control_reliance or "Unknown", 0)), 1)
	doc.inherent_rating = band(doc.inherent_score)
	doc.residual_rating = band(doc.residual_score)
	if not rated:
		doc.rating_confidence = ""
	elif "Low" in confs or len(gaps) > len(rated) / 2:
		doc.rating_confidence = "Low"
	elif "Medium" in confs or gaps:
		doc.rating_confidence = "Medium"
	else:
		doc.rating_confidence = "High"
	doc.data_gaps = "\n".join(gaps) or None
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if rated and (not before or flt(before.residual_score) != flt(doc.residual_score)):
		doc.last_assessed_on = today()
		doc.assessed_by = frappe.session.user
		doc.rating_approved_by = None
		doc.rating_approved_on = None


def rotation(doc):
	doc.audit_cycle_months = S.cycle_months(doc.residual_rating or "Medium")
	if not doc.last_audited_on:
		doc.next_audit_due = None
		doc.rotation_status = "Never Audited"
		return
	doc.next_audit_due = add_months(doc.last_audited_on, doc.audit_cycle_months)
	due = getdate(doc.next_audit_due)
	now = getdate(nowdate())
	if due < now:
		doc.rotation_status = "Overdue"
	elif due.year <= now.year:
		doc.rotation_status = "Due This Year"
	else:
		doc.rotation_status = "Not Due"


def finding_names(entity):
	return frappe.get_all("GRC Finding", filters={"auditable_entity": entity}, pluck="name")


def refresh_counts(doc):
	if doc.is_new():
		return
	names = finding_names(doc.name)
	open_ = frappe.get_all("GRC Finding", filters={"name": ["in", names or [""]], "status": ["not in", ["Closed", "Risk Accepted"]]}, pluck="name")
	doc.open_findings = len(open_)
	doc.repeat_findings = frappe.db.count("GRC Finding", {"name": ["in", names or [""]], "status": ["not in", ["Closed", "Risk Accepted"]],
		"repeat_finding": 1}) + frappe.db.count("GRC Finding", {"name": ["in", names or [""]], "recurrence_of": ["is", "set"],
		"repeat_finding": 0, "status": ["not in", ["Closed", "Risk Accepted"]]})
	base = {"reference_doctype": "GRC Finding", "reference_name": ["in", names or [""]], "status": ["not in", ["Closed", "Cancelled"]]}
	doc.open_actions = frappe.db.count("GRC Action", base)
	doc.overdue_actions = frappe.db.count("GRC Action", dict(base, due_date=["<", today()]))


def validate_entity(doc):
	if doc.is_group and doc.risk_factors and not doc.parent_grc_auditable_entity:
		pass
	score_entity(doc)
	rotation(doc)
	refresh_counts(doc)


def on_finding_validate(doc, method=None):
	if doc.source_doctype == "GRC Audit Engagement" and doc.source_name and not doc.get("engagement"):
		doc.engagement = doc.source_name
	if doc.get("engagement") and not doc.get("auditable_entity"):
		doc.auditable_entity = frappe.db.get_value("GRC Audit Engagement", doc.engagement, "auditable_entity")
	if doc.get("recurrence_of"):
		doc.repeat_finding = 1


def on_finding_insert(doc, method=None):
	"""A new Critical/High finding is a trigger event: flag the entity for re-rating."""
	if doc.get("auditable_entity") and doc.severity in ("Critical", "High"):
		flag_rerate(doc.auditable_entity, _("New {0} finding {1}").format(doc.severity, doc.name))


def flag_rerate(entity, reason):
	if not frappe.db.exists("GRC Auditable Entity", entity):
		return
	prev = frappe.db.get_value("GRC Auditable Entity", entity, "rerate_reason") or ""
	frappe.db.set_value("GRC Auditable Entity", entity, {"rerate_required": 1,
		"rerate_reason": (f"{nowdate()}: {reason}\n" + prev)[:2000]}, update_modified=False)


@frappe.whitelist()
def approve_rating(entity):
	from alphax_grc_suite.internal_audit import IA_MANAGERS, require

	require(IA_MANAGERS, _("approve entity risk ratings"))
	doc = frappe.get_doc("GRC Auditable Entity", entity)
	if not doc.residual_rating:
		frappe.throw(_("Rate the risk factors first."))
	doc.db_set({"rating_approved_by": frappe.session.user, "rating_approved_on": today(), "rerate_required": 0})
	doc.add_comment("Info", _("Risk rating {0} ({1}/100) approved").format(doc.residual_rating, doc.residual_score))
	return doc.residual_rating


@frappe.whitelist()
def load_default_factors(entity):
	doc = frappe.get_doc("GRC Auditable Entity", entity)
	doc.check_permission("write")
	have = {r.risk_factor for r in doc.risk_factors}
	for f in frappe.get_all("GRC Audit Risk Factor", filters={"enabled": 1}, fields=["name", "weight"], order_by="weight desc"):
		if f.name not in have:
			doc.append("risk_factors", {"risk_factor": f.name, "weight": f.weight})
	doc.save()
	return len(doc.risk_factors)


@frappe.whitelist()
def get_history(entity):
	frappe.has_permission("GRC Auditable Entity", "read", entity, throw=True)
	engagements = frappe.get_all("GRC Audit Engagement", filters={"auditable_entity": entity},
		fields=["name", "title", "status", "opinion", "start_date", "end_date"], order_by="start_date desc", limit=20)
	findings = frappe.get_all("GRC Finding", filters={"auditable_entity": entity},
		fields=["name", "title", "severity", "status", "theme", "repeat_finding", "creation"], order_by="creation desc", limit=50)
	alerts = frappe.get_all("GRC Monitoring Alert", filters={"auditable_entity": entity},
		fields=["name", "title", "classification", "status", "raised_on"], order_by="raised_on desc", limit=20)
	csa = frappe.get_all("GRC Self Assessment Response", filters={"auditable_entity": entity, "status": ["!=", "Draft"]},
		fields=["name", "campaign", "score_pct", "submitted_on"], order_by="submitted_on desc", limit=10)
	return {"engagements": engagements, "findings": findings, "alerts": alerts, "self_assessments": csa}


def refresh_all():
	"""Daily: keep rotation status and counts current without touching ratings."""
	for name in frappe.get_all("GRC Auditable Entity", filters={"is_group": 0, "status": "Active"}, pluck="name"):
		try:
			doc = frappe.get_doc("GRC Auditable Entity", name)
			rotation(doc)
			refresh_counts(doc)
			doc.db_set({"audit_cycle_months": doc.audit_cycle_months, "next_audit_due": doc.next_audit_due,
				"rotation_status": doc.rotation_status, "open_findings": doc.open_findings,
				"repeat_findings": doc.repeat_findings, "open_actions": doc.open_actions,
				"overdue_actions": doc.overdue_actions}, update_modified=False)
		except Exception:
			frappe.log_error(title=f"Audit universe refresh failed: {name}")
