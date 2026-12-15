# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _
from frappe.utils import add_days, getdate


def execute(filters=None):
	f = frappe._dict(filters or {})
	fw = f.framework or ("SOX-ITGC" if frappe.db.exists("GRC Framework", "SOX-ITGC") else None)
	if not fw:
		return [], []
	since = getdate(f.tested_since) if f.tested_since else add_days(getdate(), -365)
	reqs = frappe.get_list("GRC Requirement", filters={"framework": fw, "is_group": 0}, fields=["name", "ref_id", "title",
		"parent_requirement"], order_by="sequence asc, ref_id asc", limit_page_length=0)
	parents = {r.name: r.title for r in frappe.get_all("GRC Requirement", filters={"framework": fw, "is_group": 1}, fields=["name", "title"])}
	maps = {}
	for m in frappe.get_all("GRC Control Mapping", filters={"framework": fw, "parenttype": "GRC Control"}, fields=["parent", "requirement"]):
		maps.setdefault(m.requirement, []).append(m.parent)
	controls = {c for cs in maps.values() for c in cs}
	tests = {}
	if controls:
		for t in frappe.get_list("GRC Control Test", filters={"control": ("in", list(controls)), "docstatus": 1,
				"test_date": (">=", since)}, fields=["name", "control", "test_date", "result", "exceptions", "sample_size"],
				order_by="test_date desc", limit_page_length=0):
			tests.setdefault(t.control, t)
	findings = {}
	for x in frappe.get_list("GRC Finding", filters={"framework": fw, "status": ("not in", ("Closed", "Risk Accepted"))},
			fields=["requirement"], limit_page_length=0) if frappe.get_meta("GRC Finding").has_field("requirement") else []:
		findings[x.requirement] = findings.get(x.requirement, 0) + 1
	data = []
	for r in reqs:
		cs = maps.get(r.name, [])
		latest = [tests[c] for c in cs if c in tests]
		res = "Fail" if any(t.result == "Fail" for t in latest) else "Pass with Exceptions" if any(t.result == "Pass with Exceptions" for t in latest) \
			else "Pass" if latest and len(latest) == len(cs) else "Partly Tested" if latest else "Not Tested" if cs else "No Control"
		if f.result and res != f.result:
			continue
		data.append({"area": parents.get(r.parent_requirement) or "", "requirement": r.name, "ref_id": r.ref_id, "title": r.title,
			"controls": len(cs), "tested": len(latest), "result": _(res), "last_tested": max((t.test_date for t in latest), default=None),
			"exceptions": sum(t.exceptions or 0 for t in latest), "open_findings": findings.get(r.name, 0)})
	cols = [
		{"fieldname": "area", "label": _("Area"), "fieldtype": "Data", "width": 170},
		{"fieldname": "ref_id", "label": _("Ref"), "fieldtype": "Data", "width": 80},
		{"fieldname": "requirement", "label": _("Requirement"), "fieldtype": "Link", "options": "GRC Requirement", "width": 120},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 260},
		{"fieldname": "controls", "label": _("Controls"), "fieldtype": "Int", "width": 80},
		{"fieldname": "tested", "label": _("Tested"), "fieldtype": "Int", "width": 70},
		{"fieldname": "result", "label": _("Result"), "fieldtype": "Data", "width": 150},
		{"fieldname": "last_tested", "label": _("Last Tested"), "fieldtype": "Date", "width": 100},
		{"fieldname": "exceptions", "label": _("Exceptions"), "fieldtype": "Int", "width": 90},
		{"fieldname": "open_findings", "label": _("Open Findings"), "fieldtype": "Int", "width": 110},
	]
	counts = {}
	for d in data:
		counts[d["result"]] = counts.get(d["result"], 0) + 1
	chart = {"data": {"labels": list(counts), "datasets": [{"values": list(counts.values())}]}, "type": "donut"}
	done = sum(1 for d in data if d["tested"] and d["tested"] == d["controls"])
	summary = [{"label": _("Requirements"), "value": len(data), "indicator": "blue"},
		{"label": _("Fully tested"), "value": done, "indicator": "green"},
		{"label": _("Progress %"), "value": round(done * 100.0 / len(data), 1) if data else 0, "indicator": "blue"}]
	return cols, data, None, chart, summary
