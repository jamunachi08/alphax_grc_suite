# Copyright (c) 2026, Neotec Integrated Solutions
"""Risk-based, multi-year audit planning from the audit universe."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate

from alphax_grc_suite.internal_audit import CAE_ROLES, RATING_ORDER, has_any
from alphax_grc_suite.internal_audit import settings as S

TYPE_MAP = {"Assurance": "Internal", "Advisory": "Advisory", "Compliance": "Regulatory", "IT Audit": "IT Audit",
	"Follow-up": "Follow-up", "Investigation": "Investigation"}


def _rank(r):
	return RATING_ORDER.index(r) if r in RATING_ORDER else -1


def on_validate(doc, method=None):
	doc.total_days = sum(flt(r.planned_days) for r in doc.items)
	doc.utilisation_pct = round(doc.total_days / flt(doc.available_days) * 100, 1) if flt(doc.available_days) else 0
	universe = frappe.get_all("GRC Auditable Entity", filters={"is_group": 0, "status": "Active"},
		fields=["name", "residual_rating"])
	planned = {r.auditable_entity for r in doc.items if r.auditable_entity and r.item_status != "Cancelled"}
	doc.entities_in_universe = len(universe)
	doc.entities_planned = len(planned)
	uncovered = [u.name for u in universe if u.residual_rating in ("High", "Critical") and u.name not in planned]
	doc.high_risk_uncovered = len(uncovered)
	doc.coverage_note = (_("Not planned: {0}").format(", ".join(uncovered[:15])) + (" ..." if len(uncovered) > 15 else "")) if uncovered else None
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if before and before.status != doc.status:
		if doc.status == "Approved" and not has_any(CAE_ROLES):
			frappe.throw(_("Only the Chief Audit Executive records the plan as approved."))
		if doc.status == "Approved":
			if not doc.committee_meeting:
				frappe.msgprint(_("Tip: link the committee meeting that approved the plan for the GIAS 8.1/9.4 evidence trail."), alert=True)
			doc.committee_approved_on = doc.committee_approved_on or getdate()
			doc.approved_by = doc.approved_by or frappe.session.user
	if before and before.status in ("Approved", "In Execution"):
		before_items = {(r.auditable_entity or r.auditable_area, r.plan_year_item) for r in before.items}
		now_items = {(r.auditable_entity or r.auditable_area, r.plan_year_item) for r in doc.items}
		if before_items != now_items:
			if len(doc.changes) <= len(before.changes):
				frappe.throw(_("The plan is approved. Record each addition or removal in Plan Changes with its trigger and reason."))
			doc.plan_version = cint(doc.plan_version) + 1


@frappe.whitelist()
def generate_items(plan):
	doc = frappe.get_doc("GRC Audit Plan", plan)
	doc.check_permission("write")
	if doc.status not in ("Draft", "Under CAE Review"):
		frappe.throw(_("Generate items only while the plan is in Draft or CAE review."))
	horizon = max(1, cint(doc.horizon_years) if doc.plan_type == "Multi-Year Rolling" else 1)
	first = cint(doc.plan_year) or getdate().year
	years = list(range(first, first + horizon))
	floor = _rank(doc.min_rating or "Medium")
	existing = {(r.auditable_entity, cint(r.plan_year_item)) for r in doc.items if r.auditable_entity}
	cands = []
	for e in frappe.get_all("GRC Auditable Entity", filters={"is_group": 0, "status": "Active"},
		fields=["name", "entity_name", "residual_rating", "residual_score", "rotation_status", "next_audit_due",
			"last_audited_on", "open_findings", "repeat_findings", "rerate_required", "entity_owner", "audit_cycle_months"]):
		rank = _rank(e.residual_rating)
		overdue = e.rotation_status in ("Overdue", "Never Audited")
		if rank < floor and not (overdue and rank >= 0):
			continue
		if overdue or e.rotation_status == "Due This Year" or not e.next_audit_due:
			year = first
		else:
			year = getdate(e.next_audit_due).year
		if year not in years:
			if rank >= _rank("High") and horizon == 1:
				year = first
			else:
				continue
		prio = flt(e.residual_score) + (15 if e.rotation_status == "Overdue" else 0) + (10 if e.rotation_status == "Never Audited" else 0) \
			+ 3 * cint(e.repeat_findings) + (5 if e.rerate_required else 0)
		cands.append((year, prio, e))
	added = 0
	per_year_days = {}
	for year, prio, e in sorted(cands, key=lambda x: (x[0], -x[1])):
		if (e.name, year) in existing:
			continue
		days = S.planned_days(e.residual_rating or "Medium")
		used = per_year_days.get(year, 0)
		quarter = "Q" + str(min(4, 1 + int(used / max(1.0, (flt(doc.available_days) or 240) / 4))))
		per_year_days[year] = used + days
		reasons = [f"residual {e.residual_rating or 'unrated'} ({flt(e.residual_score)}/100)"]
		reasons.append(f"last audited {e.last_audited_on}" if e.last_audited_on else "never audited")
		reasons.append(f"rotation {e.rotation_status or '-'} (cycle {cint(e.audit_cycle_months)} months)")
		if cint(e.open_findings):
			reasons.append(f"{cint(e.open_findings)} open finding(s)")
		if e.rerate_required:
			reasons.append("trigger event since last rating")
		doc.append("items", {"auditable_entity": e.name, "auditable_area": e.entity_name, "plan_year_item": year,
			"quarter": quarter, "risk_rating": e.residual_rating if e.residual_rating in RATING_ORDER else "Medium",
			"planned_days": days, "priority_score": round(prio, 1), "audit_type": "Assurance", "item_status": "Planned",
			"rationale": "; ".join(reasons)})
		added += 1
	doc.save()
	return {"added": added, "high_risk_uncovered": doc.high_risk_uncovered, "utilisation_pct": doc.utilisation_pct}


@frappe.whitelist()
def create_engagement(plan, row):
	doc = frappe.get_doc("GRC Audit Plan", plan)
	doc.check_permission("write")
	if doc.status not in ("Approved", "In Execution"):
		frappe.throw(_("Engagements are launched from an approved plan."))
	item = next((r for r in doc.items if r.name == row), None)
	if not item:
		frappe.throw(_("Plan row not found."))
	if item.engagement:
		return item.engagement
	ent = frappe.db.get_value("GRC Auditable Entity", item.auditable_entity,
		["description", "objectives", "department", "client"], as_dict=True) if item.auditable_entity else frappe._dict()
	eng = frappe.get_doc({"doctype": "GRC Audit Engagement",
		"title": f"{item.plan_year_item or doc.plan_year} {item.quarter or ''} {item.auditable_area}".replace("  ", " ").strip()[:140],
		"audit_plan": doc.name, "plan_item_ref": item.name, "auditable_entity": item.auditable_entity, "framework": item.framework,
		"audit_type": TYPE_MAP.get(item.audit_type, "Internal"), "status": "Planning", "lead_auditor": item.lead_auditor,
		"auditee_department": ent.get("department"), "client": ent.get("client") or doc.get("client"),
		"start_date": item.planned_start, "end_date": item.planned_end or (add_days(item.planned_start, 45) if item.planned_start else None),
		"scope": ent.get("description"), "objectives": ent.get("objectives"), "budget_hours": flt(item.planned_days) * 8,
		"team": [{"user": item.lead_auditor, "team_role": "Engagement Lead", "hours_planned": flt(item.planned_days) * 8}] if item.lead_auditor else []})
	eng.insert()
	item.engagement = eng.name
	item.item_status = "In Progress"
	if doc.status == "Approved":
		doc.status = "In Execution"
	doc.save()
	return eng.name


@frappe.whitelist()
def add_ad_hoc(plan, auditable_entity, reason, trigger="Risk Event", significant=0):
	doc = frappe.get_doc("GRC Audit Plan", plan)
	doc.check_permission("write")
	name = frappe.db.get_value("GRC Auditable Entity", auditable_entity, ["entity_name", "residual_rating"], as_dict=True)
	if not name:
		frappe.throw(_("Unknown auditable entity"))
	doc.append("items", {"auditable_entity": auditable_entity, "auditable_area": name.entity_name, "plan_year_item": doc.plan_year,
		"risk_rating": name.residual_rating if name.residual_rating in RATING_ORDER else "High", "is_ad_hoc": 1, "item_status": "Planned",
		"planned_days": S.planned_days(name.residual_rating or "High"), "rationale": reason, "audit_type": "Assurance"})
	doc.append("changes", {"change_type": "Added", "trigger": trigger, "auditable_entity": auditable_entity, "reason": reason,
		"approved_by": frappe.session.user, "significant": cint(significant)})
	doc.save()
	return doc.name
