# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {"engagement": ["is", "set"]}
	if f.from_date:
		cond["creation"] = [">=", f.from_date]
	if f.only_open:
		cond["status"] = ["not in", ["Closed", "Risk Accepted"]]
	data = frappe.get_list("GRC Finding", filters=cond, fields=["name", "theme", "root_cause_category", "severity", "status", "repeat_finding",
		"auditable_entity", "department"], limit_page_length=0)
	groups = {}
	for r in data:
		key = (r.theme or _("(no theme)"), r.root_cause_category or _("(not set)"))
		g = groups.setdefault(key, frappe._dict(theme=key[0], root_cause=key[1], total=0, open=0, critical_high=0, repeat=0, entities=set(), sample=[]))
		g.total += 1
		g.open += r.status not in ("Closed", "Risk Accepted")
		g.critical_high += r.severity in ("Critical", "High")
		g.repeat += r.repeat_finding or 0
		if r.auditable_entity:
			g.entities.add(r.auditable_entity)
		if len(g.sample) < 5:
			g.sample.append(r.name)
	rows = []
	for g in sorted(groups.values(), key=lambda x: (-x.total, -x.critical_high)):
		g.entity_count = len(g.entities)
		g.findings = ", ".join(g.sample)
		g.pop("entities"); g.pop("sample")
		rows.append(g)
	cols = [
		{"fieldname": "theme", "label": _("Theme"), "fieldtype": "Data", "width": 220},
		{"fieldname": "root_cause", "label": _("Root Cause"), "fieldtype": "Data", "width": 160},
		{"fieldname": "total", "label": _("Findings"), "fieldtype": "Int", "width": 80},
		{"fieldname": "open", "label": _("Open"), "fieldtype": "Int", "width": 70},
		{"fieldname": "critical_high", "label": _("Critical/High"), "fieldtype": "Int", "width": 100},
		{"fieldname": "repeat", "label": _("Repeat"), "fieldtype": "Int", "width": 70},
		{"fieldname": "entity_count", "label": _("Entities Affected"), "fieldtype": "Int", "width": 110},
		{"fieldname": "findings", "label": _("Examples"), "fieldtype": "Data", "width": 260},
	]
	top = rows[:8]
	chart = {"data": {"labels": [r.theme[:24] for r in top], "datasets": [{"name": _("Findings"), "values": [r.total for r in top]}]}, "type": "bar"}
	return cols, rows, None, chart
