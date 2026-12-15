# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {"is_group": 0}
	for k in ("residual_rating", "rotation_status", "entity_type"):
		if f.get(k):
			cond[k] = f.get(k)
	rows = frappe.get_list("GRC Auditable Entity", filters=cond, fields=["name", "entity_type", "parent_grc_auditable_entity as parent",
		"residual_score", "residual_rating", "rating_confidence", "rating_approved_on", "last_audited_on", "next_audit_due", "rotation_status",
		"open_findings", "repeat_findings", "overdue_actions", "rerate_required"], order_by="residual_score desc", limit_page_length=0)
	cov = {}
	for c in frappe.get_all("GRC Assurance Coverage", filters={"parenttype": "GRC Auditable Entity"}, fields=["parent", "provider", "coverage"]):
		if c.coverage != "None":
			cov.setdefault(c.parent, []).append(f"{c.provider} ({c.coverage})")
	planned = {r.auditable_entity for r in frappe.get_all("GRC Audit Plan Item", filters={"plan_year_item": frappe.utils.getdate().year,
		"item_status": ["!=", "Cancelled"]}, fields=["auditable_entity"])}
	for r in rows:
		r.other_assurance = ", ".join(cov.get(r.name, []))
		r.in_current_plan = 1 if r.name in planned else 0
	cols = [
		{"fieldname": "name", "label": _("Entity"), "fieldtype": "Link", "options": "GRC Auditable Entity", "width": 200},
		{"fieldname": "entity_type", "label": _("Type"), "fieldtype": "Data", "width": 110},
		{"fieldname": "residual_score", "label": _("Score"), "fieldtype": "Float", "width": 70},
		{"fieldname": "residual_rating", "label": _("Rating"), "fieldtype": "Data", "width": 80},
		{"fieldname": "rating_confidence", "label": _("Confidence"), "fieldtype": "Data", "width": 90},
		{"fieldname": "last_audited_on", "label": _("Last Audited"), "fieldtype": "Date", "width": 100},
		{"fieldname": "next_audit_due", "label": _("Next Due"), "fieldtype": "Date", "width": 100},
		{"fieldname": "rotation_status", "label": _("Rotation"), "fieldtype": "Data", "width": 110},
		{"fieldname": "in_current_plan", "label": _("In This Year's Plan"), "fieldtype": "Check", "width": 90},
		{"fieldname": "open_findings", "label": _("Open Findings"), "fieldtype": "Int", "width": 90},
		{"fieldname": "repeat_findings", "label": _("Repeat"), "fieldtype": "Int", "width": 70},
		{"fieldname": "overdue_actions", "label": _("Overdue Actions"), "fieldtype": "Int", "width": 90},
		{"fieldname": "other_assurance", "label": _("Other Assurance"), "fieldtype": "Data", "width": 260},
		{"fieldname": "rerate_required", "label": _("Re-rate"), "fieldtype": "Check", "width": 70},
	]
	counts = {}
	for r in rows:
		counts[r.residual_rating or "Unrated"] = counts.get(r.residual_rating or "Unrated", 0) + 1
	labels = [k for k in ("Critical", "High", "Medium", "Low", "Unrated") if k in counts]
	chart = {"data": {"labels": labels, "datasets": [{"name": _("Entities"), "values": [counts[k] for k in labels]}]}, "type": "bar"}
	uncovered = sum(1 for r in rows if r.residual_rating in ("High", "Critical") and not r.in_current_plan)
	summary = [{"value": len(rows), "label": _("Auditable entities"), "datatype": "Int"},
		{"value": sum(1 for r in rows if r.rotation_status in ("Overdue", "Never Audited")), "label": _("Overdue or never audited"), "datatype": "Int", "indicator": "Red"},
		{"value": uncovered, "label": _("High/critical not in this year's plan"), "datatype": "Int", "indicator": "Orange"}]
	return cols, rows, None, chart, summary
