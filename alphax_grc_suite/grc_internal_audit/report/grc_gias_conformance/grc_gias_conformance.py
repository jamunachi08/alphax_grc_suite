# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {"status": ["!=", "Draft"]}
	if f.from_date:
		cond["creation"] = [">=", f.from_date]
	reviews = frappe.get_list("GRC QA Review", filters=cond, pluck="name", limit_page_length=0)
	lines = frappe.get_all("GRC QA Review Line", filters={"parent": ["in", reviews or [""]]}, fields=["standard", "result", "auto_result"])
	std = {s.name: s for s in frappe.get_all("GRC GIAS Standard", fields=["name", "title", "domain", "level"])}
	agg = {}
	for l in lines:
		r = l.result or l.auto_result
		if not r or r == "Not Applicable":
			continue
		a = agg.setdefault(l.standard, frappe._dict(standard=l.standard, conforms=0, partial=0, nonconform=0))
		a.conforms += r == "Conforms"
		a.partial += r == "Partially Conforms"
		a.nonconform += r == "Does Not Conform"
	rows = []
	for code in sorted(std, key=lambda c: [int(x) for x in c.split(".")]):
		a = agg.get(code) or frappe._dict(standard=code, conforms=0, partial=0, nonconform=0)
		tested = a.conforms + a.partial + a.nonconform
		a.update({"title": std[code].title, "domain": std[code].domain, "level": std[code].level, "tested": tested,
			"score": round((a.conforms + 0.5 * a.partial) / tested * 100, 1) if tested else None})
		rows.append(a)
	cols = [
		{"fieldname": "standard", "label": _("Standard"), "fieldtype": "Link", "options": "GRC GIAS Standard", "width": 80},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 300},
		{"fieldname": "domain", "label": _("Domain"), "fieldtype": "Data", "width": 220},
		{"fieldname": "level", "label": _("Level"), "fieldtype": "Data", "width": 90},
		{"fieldname": "tested", "label": _("Reviews"), "fieldtype": "Int", "width": 70},
		{"fieldname": "conforms", "label": _("Conforms"), "fieldtype": "Int", "width": 80},
		{"fieldname": "partial", "label": _("Partial"), "fieldtype": "Int", "width": 70},
		{"fieldname": "nonconform", "label": _("Does Not"), "fieldtype": "Int", "width": 80},
		{"fieldname": "score", "label": _("Score %"), "fieldtype": "Percent", "width": 90},
	]
	scored = [r.score for r in rows if r.score is not None]
	summary = [{"value": round(sum(scored) / len(scored), 1) if scored else 0, "label": _("Average conformance"), "datatype": "Percent"},
		{"value": sum(1 for r in rows if r.nonconform), "label": _("Standards with nonconformance"), "datatype": "Int", "indicator": "Red"},
		{"value": len(reviews), "label": _("QA reviews"), "datatype": "Int"}]
	return cols, rows, None, None, summary
