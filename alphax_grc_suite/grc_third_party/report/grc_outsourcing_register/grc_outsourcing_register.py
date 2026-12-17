# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _
from frappe.utils import date_diff, flt, nowdate


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {"status": ("in", ("Active", "Expiring"))} if not f.include_ended else {}
	if f.only_outsourcing:
		cond["is_outsourcing"] = 1
	if f.only_material:
		cond["is_material"] = 1
	rows = frappe.get_list("GRC Third Party Contract", filters=cond, limit_page_length=0, order_by="end_date asc",
		fields=["name", "contract_title", "third_party", "status", "is_outsourcing", "is_material", "service_criticality", "end_date",
			"notice_days", "auto_renew", "annual_value", "data_location", "regulator_notified_on", "exit_plan", "right_to_audit", "gaps"])
	total = sum(flt(r.annual_value) for r in rows) or 0
	by_party = {}
	for r in rows:
		by_party[r.third_party] = by_party.get(r.third_party, 0) + flt(r.annual_value)
		r.days_to_end = date_diff(r.end_date, nowdate()) if r.end_date else None
		r.notice_by = frappe.utils.add_days(r.end_date, -(r.notice_days or 0)) if r.end_date else None
	for r in rows:
		r.concentration = round(by_party[r.third_party] * 100.0 / total, 1) if total else 0
	cols = [
		{"fieldname": "name", "label": _("Contract"), "fieldtype": "Link", "options": "GRC Third Party Contract", "width": 110},
		{"fieldname": "contract_title", "label": _("Title"), "fieldtype": "Data", "width": 180},
		{"fieldname": "third_party", "label": _("Third Party"), "fieldtype": "Link", "options": "GRC Third Party", "width": 150},
		{"fieldname": "service_criticality", "label": _("Criticality"), "fieldtype": "Data", "width": 90},
		{"fieldname": "is_material", "label": _("Material"), "fieldtype": "Check", "width": 70},
		{"fieldname": "regulator_notified_on", "label": _("Regulator Notified"), "fieldtype": "Date", "width": 110},
		{"fieldname": "data_location", "label": _("Data Location"), "fieldtype": "Data", "width": 110},
		{"fieldname": "end_date", "label": _("End Date"), "fieldtype": "Date", "width": 100},
		{"fieldname": "notice_by", "label": _("Give Notice By"), "fieldtype": "Date", "width": 110},
		{"fieldname": "days_to_end", "label": _("Days Left"), "fieldtype": "Int", "width": 80},
		{"fieldname": "annual_value", "label": _("Annual Value"), "fieldtype": "Currency", "width": 120},
		{"fieldname": "concentration", "label": _("Spend Concentration %"), "fieldtype": "Percent", "width": 110},
		{"fieldname": "exit_plan", "label": _("Exit Plan"), "fieldtype": "Check", "width": 70},
		{"fieldname": "gaps", "label": _("Safeguard Gaps"), "fieldtype": "Data", "width": 220},
	]
	top = sorted(by_party.items(), key=lambda x: -x[1])[:8]
	chart = {"data": {"labels": [p for p, _v in top], "datasets": [{"name": _("Annual Value"), "values": [v for _p, v in top]}]},
		"type": "bar"} if top and total else None
	material = [r for r in rows if r.is_material]
	summary = [
		{"label": _("Contracts"), "value": len(rows), "indicator": "blue"},
		{"label": _("Material outsourcing"), "value": len(material), "indicator": "orange"},
		{"label": _("Not notified to regulator"), "value": sum(1 for r in material if not r.regulator_notified_on),
			"indicator": "red" if any(not r.regulator_notified_on for r in material) else "green"},
		{"label": _("Largest provider share"), "value": f"{max([r.concentration for r in rows] or [0])}%", "indicator": "gray"},
	]
	return cols, rows, None, chart, summary
