# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {}
	if f.audit_plan:
		cond["audit_plan"] = f.audit_plan
	engs = frappe.get_list("GRC Audit Engagement", filters=cond, pluck="name", limit_page_length=0)
	team = frappe.get_all("GRC Engagement Team Member", filters={"parent": ["in", engs or [""]], "parenttype": "GRC Audit Engagement"},
		fields=["user", "full_name", "parent", "hours_planned", "hours_actual", "hourly_rate"])
	cap = flt(f.capacity_hours) or 1600
	by = {}
	for t in team:
		g = by.setdefault(t.user, frappe._dict(user=t.user, full_name=t.full_name, engagements=set(), planned=0, actual=0, cost=0))
		g.engagements.add(t.parent)
		g.planned += flt(t.hours_planned)
		g.actual += flt(t.hours_actual)
		g.cost += flt(t.hours_actual) * flt(t.hourly_rate)
	rows = []
	for g in sorted(by.values(), key=lambda x: -x.planned):
		g.engagement_count = len(g.engagements)
		g.pop("engagements")
		g.utilisation = round(g.planned / cap * 100, 1)
		g.variance = round(g.actual - g.planned, 1)
		rows.append(g)
	cols = [
		{"fieldname": "user", "label": _("Auditor"), "fieldtype": "Link", "options": "User", "width": 200},
		{"fieldname": "full_name", "label": _("Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "engagement_count", "label": _("Engagements"), "fieldtype": "Int", "width": 100},
		{"fieldname": "planned", "label": _("Planned Hours"), "fieldtype": "Float", "width": 110},
		{"fieldname": "actual", "label": _("Actual Hours"), "fieldtype": "Float", "width": 110},
		{"fieldname": "variance", "label": _("Variance"), "fieldtype": "Float", "width": 90},
		{"fieldname": "utilisation", "label": _("Planned Utilisation %"), "fieldtype": "Percent", "width": 130},
		{"fieldname": "cost", "label": _("Labour Cost (SAR)"), "fieldtype": "Currency", "width": 130},
	]
	chart = {"data": {"labels": [r.full_name or r.user for r in rows[:12]], "datasets": [{"name": _("Planned"), "values": [r.planned for r in rows[:12]]},
		{"name": _("Actual"), "values": [r.actual for r in rows[:12]]}]}, "type": "bar"}
	return cols, rows, None, chart
