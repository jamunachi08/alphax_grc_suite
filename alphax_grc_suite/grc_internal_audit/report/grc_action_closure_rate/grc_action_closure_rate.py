# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _
from frappe.utils import getdate, nowdate


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {"reference_doctype": "GRC Finding", "status": ["!=", "Cancelled"]}
	if f.from_date:
		cond["creation"] = [">=", f.from_date]
	acts = frappe.get_list("GRC Action", filters=cond, fields=["name", "reference_name", "status", "due_date", "closed_on",
		"extension_count", "closure_evidence_review"], limit_page_length=0)
	dept = {r.name: r.department for r in frappe.get_all("GRC Finding", filters={"name": ["in", [a.reference_name for a in acts] or [""]]},
		fields=["name", "department"])}
	today = getdate(nowdate())
	groups = {}
	for a in acts:
		d = dept.get(a.reference_name) or _("(no department)")
		g = groups.setdefault(d, frappe._dict(department=d, total=0, closed=0, on_time=0, overdue=0, extended=0, verified=0))
		g.total += 1
		if a.status == "Closed":
			g.closed += 1
			if a.closed_on and a.due_date and getdate(a.closed_on) <= getdate(a.due_date):
				g.on_time += 1
			if a.closure_evidence_review == "Sufficient":
				g.verified += 1
		elif a.due_date and getdate(a.due_date) < today:
			g.overdue += 1
		g.extended += 1 if (a.extension_count or 0) > 0 else 0
	rows = sorted(groups.values(), key=lambda g: -g.total)
	for g in rows:
		g.closure_rate = round(g.closed / g.total * 100, 1) if g.total else 0
		g.on_time_rate = round(g.on_time / g.closed * 100, 1) if g.closed else 0
	cols = [
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Data", "width": 200},
		{"fieldname": "total", "label": _("Actions"), "fieldtype": "Int", "width": 80},
		{"fieldname": "closed", "label": _("Closed"), "fieldtype": "Int", "width": 80},
		{"fieldname": "closure_rate", "label": _("Closure %"), "fieldtype": "Percent", "width": 90},
		{"fieldname": "on_time_rate", "label": _("Closed On Time %"), "fieldtype": "Percent", "width": 110},
		{"fieldname": "verified", "label": _("Closed on Verified Evidence"), "fieldtype": "Int", "width": 120},
		{"fieldname": "overdue", "label": _("Overdue"), "fieldtype": "Int", "width": 80},
		{"fieldname": "extended", "label": _("Extended"), "fieldtype": "Int", "width": 80},
	]
	chart = {"data": {"labels": [r.department[:20] for r in rows[:10]], "datasets": [{"name": _("Closure %"), "values": [r.closure_rate for r in rows[:10]]}]}, "type": "bar"}
	return cols, rows, None, chart
