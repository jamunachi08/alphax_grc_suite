import frappe
from frappe import _
from frappe.utils import add_days, getdate


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {"event_time": ("between", [f.from_date or add_days(getdate(), -30), add_days(f.to_date or getdate(), 1)])}
	if f.event_type:
		cond["event_type"] = f.event_type
	if f.reference_doctype:
		cond["reference_doctype"] = f.reference_doctype
	rows = frappe.get_list("GRC Ledger Entry", filters=cond, fields=["name", "event_time", "event_type", "reference_doctype",
		"reference_name", "previous_value", "current_value", "actor", "summary"], order_by="event_time desc", limit_page_length=0)
	cols = [
		{"fieldname": "event_time", "label": _("Time"), "fieldtype": "Datetime", "width": 160},
		{"fieldname": "event_type", "label": _("Event"), "fieldtype": "Data", "width": 190},
		{"fieldname": "reference_doctype", "label": _("Type"), "fieldtype": "Data", "width": 140},
		{"fieldname": "reference_name", "label": _("Document"), "fieldtype": "Dynamic Link", "options": "reference_doctype", "width": 130},
		{"fieldname": "previous_value", "label": _("From"), "fieldtype": "Data", "width": 130},
		{"fieldname": "current_value", "label": _("To"), "fieldtype": "Data", "width": 130},
		{"fieldname": "actor", "label": _("By"), "fieldtype": "Link", "options": "User", "width": 140},
		{"fieldname": "summary", "label": _("Summary"), "fieldtype": "Data", "width": 300},
		{"fieldname": "name", "label": _("Entry"), "fieldtype": "Link", "options": "GRC Ledger Entry", "width": 120},
	]
	counts = {}
	for r in rows:
		counts[r.event_type] = counts.get(r.event_type, 0) + 1
	top = sorted(counts.items(), key=lambda x: -x[1])[:8]
	chart = {"data": {"labels": [k for k, _v in top], "datasets": [{"name": _("Events"), "values": [v for _k, v in top]}]},
		"type": "bar"} if top else None
	return cols, rows, None, chart
