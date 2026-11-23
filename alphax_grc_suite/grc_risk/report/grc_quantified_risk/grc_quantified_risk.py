import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {"risk": f.risk} if f.risk else {}
	rows = frappe.get_list("GRC Loss Scenario", filters=cond, fields=["name", "scenario_name", "risk", "lef", "annual_probability",
		"ale_mean", "ale_p90", "ale_p95", "treatment_cost", "risk_reduction", "rosi", "control_strength"], order_by="ale_mean desc",
		limit_page_length=0)
	cols = [
		{"fieldname": "name", "label": _("Scenario"), "fieldtype": "Link", "options": "GRC Loss Scenario", "width": 100},
		{"fieldname": "scenario_name", "label": _("Title"), "fieldtype": "Data", "width": 240},
		{"fieldname": "risk", "label": _("Risk"), "fieldtype": "Link", "options": "GRC Risk", "width": 100},
		{"fieldname": "control_strength", "label": _("Control Strength"), "fieldtype": "Data", "width": 110},
		{"fieldname": "lef", "label": _("Loss Events / yr"), "fieldtype": "Float", "width": 110},
		{"fieldname": "annual_probability", "label": _("P(≥1 loss)"), "fieldtype": "Percent", "width": 90},
		{"fieldname": "ale_mean", "label": _("Expected Annual Loss"), "fieldtype": "Currency", "width": 150},
		{"fieldname": "ale_p90", "label": _("P90"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "ale_p95", "label": _("P95"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "treatment_cost", "label": _("Treatment Cost"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "risk_reduction", "label": _("Risk Reduction"), "fieldtype": "Currency", "width": 130},
		{"fieldname": "rosi", "label": _("ROSI %"), "fieldtype": "Percent", "width": 80},
	]
	total = sum(r.ale_mean or 0 for r in rows)
	summary = [{"label": _("Expected annual loss"), "value": total, "datatype": "Currency", "indicator": "orange"},
		{"label": _("Treatments with positive ROSI"), "value": sum(1 for r in rows if (r.rosi or 0) > 0), "indicator": "green"}]
	chart = {"data": {"labels": [r.scenario_name[:24] for r in rows[:10]], "datasets": [{"name": _("ALE"), "values": [r.ale_mean or 0 for r in rows[:10]]}]},
		"type": "bar"} if rows else None
	return cols, rows, None, chart, summary
