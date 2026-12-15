# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _
from frappe.utils import flt


def execute(filters=None):
	f = frappe._dict(filters or {})
	data = []
	if f.source in (None, "", "Automated Check"):
		for c in frappe.get_list("GRC Check", filters={"enabled": 1}, fields=["name", "title", "frequency", "control", "last_run_on",
				"last_status", "last_violations"], limit_page_length=0):
			data.append({"source": _("Automated Check"), "doctype": "GRC Check", "record": c.name, "title": c.title, "control": c.control,
				"frequency": _(c.frequency or ""), "last_run": c.last_run_on, "result": _(c.last_status or "Not Run"),
				"tested": None, "exceptions": c.last_violations or 0, "rate": None, "failing": c.last_status in ("Fail", "Error")})
	if f.source in (None, "", "Evidence Rule"):
		for r in frappe.get_list("GRC Evidence Rule", filters={"is_active": 1}, fields=["name", "rule_name", "control_reference",
				"source_doctype", "last_evaluated", "last_pass_count", "last_fail_count", "last_pass_rate", "evaluate_on_save"],
				limit_page_length=0):
			tested = (r.last_pass_count or 0) + (r.last_fail_count or 0)
			data.append({"source": _("Evidence Rule"), "doctype": "GRC Evidence Rule", "record": r.name, "title": r.rule_name,
				"control": r.control_reference, "frequency": _("On save") if r.evaluate_on_save else _("Daily"), "last_run": r.last_evaluated,
				"result": _("Fail") if r.last_fail_count else (_("Pass") if tested else _("Not Run")), "tested": tested,
				"exceptions": r.last_fail_count or 0, "rate": round(100 - flt(r.last_pass_rate), 1) if tested else None,
				"failing": bool(r.last_fail_count)})
	if f.source in (None, "", "Data Analytic"):
		for a in frappe.get_list("GRC Audit Analytic", filters={"frequency": ("!=", "Manual")} if not f.include_manual else {},
				fields=["name", "title", "frequency", "control", "last_run_on", "population_count", "exception_count", "exception_rate",
					"alert_threshold"], limit_page_length=0):
			failing = (a.exception_count or 0) > (a.alert_threshold or 0) if a.last_run_on else False
			data.append({"source": _("Data Analytic"), "doctype": "GRC Audit Analytic", "record": a.name, "title": a.title,
				"control": a.control, "frequency": _(a.frequency or ""), "last_run": a.last_run_on,
				"result": (_("Exceptions") if a.exception_count else _("Pass")) if a.last_run_on else _("Not Run"),
				"tested": a.population_count, "exceptions": a.exception_count or 0, "rate": a.exception_rate, "failing": failing})
	if f.only_failing:
		data = [d for d in data if d["failing"]]
	data.sort(key=lambda d: (not d["failing"], d["source"], d["title"] or ""))
	cols = [
		{"fieldname": "source", "label": _("Source"), "fieldtype": "Data", "width": 130},
		{"fieldname": "doctype", "label": _("Type"), "fieldtype": "Link", "options": "DocType", "hidden": 1},
		{"fieldname": "record", "label": _("Record"), "fieldtype": "Dynamic Link", "options": "doctype", "width": 150},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 260},
		{"fieldname": "control", "label": _("Control"), "fieldtype": "Data", "width": 110},
		{"fieldname": "frequency", "label": _("Frequency"), "fieldtype": "Data", "width": 90},
		{"fieldname": "last_run", "label": _("Last Run"), "fieldtype": "Datetime", "width": 150},
		{"fieldname": "result", "label": _("Result"), "fieldtype": "Data", "width": 100},
		{"fieldname": "tested", "label": _("Records Tested"), "fieldtype": "Int", "width": 110},
		{"fieldname": "exceptions", "label": _("Exceptions"), "fieldtype": "Int", "width": 90},
		{"fieldname": "rate", "label": _("Exception Rate"), "fieldtype": "Percent", "width": 110},
	]
	by = {}
	for d in data:
		k = d["source"]
		g = by.setdefault(k, [0, 0])
		g[0] += 1
		g[1] += 1 if d["failing"] else 0
	chart = {"data": {"labels": list(by), "datasets": [{"name": _("Passing"), "values": [v[0] - v[1] for v in by.values()]},
		{"name": _("Failing"), "values": [v[1] for v in by.values()]}]}, "type": "bar", "barOptions": {"stacked": 1},
		"colors": ["#2e9d5b", "#c0392b"]}
	summary = [{"label": _("Monitors"), "value": len(data), "indicator": "blue"},
		{"label": _("Failing"), "value": sum(1 for d in data if d["failing"]), "indicator": "red"}]
	for d in data:
		d.pop("failing")
	return cols, data, None, chart, summary
