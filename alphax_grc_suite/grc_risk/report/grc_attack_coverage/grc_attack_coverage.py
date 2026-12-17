# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _

from alphax_grc_suite.api.threat_intel import coverage

LEVEL = {0: "No control", 1: "Partly mitigated", 2: "Mostly mitigated", 3: "Fully mitigated"}


def execute(filters=None):
	f = frappe._dict(filters or {})
	cov = coverage()
	tactic_names = dict(frappe.get_all("GRC ATTACK Tactic", fields=["name", "tactic_name"], as_list=1))
	rows = []
	for c in cov.values():
		if f.tactic and f.tactic not in c["tactics"]:
			continue
		if not f.include_subtechniques and c["sub"]:
			continue
		if f.only_threats and not c["threat"]:
			continue
		if f.only_gaps and c["level"] == 3:
			continue
		rows.append({"technique": c["id"], "technique_name": c["name"], "tactics": ", ".join(tactic_names.get(t, t) for t in c["tactics"]),
			"threat": 1 if c["threat"] else 0, "mitigations": len(c["mitigations"]), "implemented": len(c["implemented"]),
			"coverage": _(LEVEL[c["level"]]), "missing": ", ".join(m for m in c["mitigations"] if m not in c["implemented"]),
			"controls": ", ".join(c["controls"])})
	rows.sort(key=lambda r: (-r["threat"], r["implemented"] / r["mitigations"] if r["mitigations"] else 0, r["technique"]))
	cols = [
		{"fieldname": "technique", "label": _("Technique"), "fieldtype": "Link", "options": "GRC ATTACK Technique", "width": 110},
		{"fieldname": "technique_name", "label": _("Name"), "fieldtype": "Data", "width": 220},
		{"fieldname": "tactics", "label": _("Tactics"), "fieldtype": "Data", "width": 180},
		{"fieldname": "threat", "label": _("In Threat Register"), "fieldtype": "Check", "width": 90},
		{"fieldname": "mitigations", "label": _("Mitigations"), "fieldtype": "Int", "width": 90},
		{"fieldname": "implemented", "label": _("Implemented"), "fieldtype": "Int", "width": 100},
		{"fieldname": "coverage", "label": _("Coverage"), "fieldtype": "Data", "width": 130},
		{"fieldname": "missing", "label": _("Missing Mitigations"), "fieldtype": "Data", "width": 200},
		{"fieldname": "controls", "label": _("Controls"), "fieldtype": "Data", "width": 200},
	]
	counts = {}
	for r in rows:
		counts[r["coverage"]] = counts.get(r["coverage"], 0) + 1
	order = [_(LEVEL[i]) for i in range(4)]
	chart = {"data": {"labels": order, "datasets": [{"name": _("Techniques"), "values": [counts.get(l, 0) for l in order]}]},
		"type": "donut", "colors": ["#b8c2cc", "#e3b23c", "#7cc596", "#2e9d5b"]}
	return cols, rows, None, chart
