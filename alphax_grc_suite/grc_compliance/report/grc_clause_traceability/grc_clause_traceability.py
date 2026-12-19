# Copyright (c) 2026, Neotec Integrated Solutions
"""Clause to evidence: one row per obligation, from the regulatory clause to its control, change, tests, closure
evidence and latest monitoring result."""

import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {}
	for k in ("regulator", "stage", "client"):
		if f.get(k):
			cond[k] = f.get(k)
	if f.get("requirement"):
		cond["name"] = f.requirement
	reqs = frappe.get_list("GRC Compliance Requirement", filters=cond, fields=["name", "title", "regulator", "circular_ref", "stage", "released_on"],
		order_by="regulator asc, name asc", limit_page_length=0)
	rows = []
	for r in reqs:
		doc = frappe.get_doc("GRC Compliance Requirement", r.name)
		changes = ", ".join(f"{c.reference} ({_(c.status)})" for c in doc.change_refs if c.status != "Cancelled")
		ev_total = len(doc.evidence)
		ev_ok = 0
		for e in doc.evidence:
			v = frappe.db.get_value("GRC Evidence", e.evidence, ["review_status", "reviewer", "collected_by", "owner"], as_dict=True)
			if v and v.review_status == "Accepted" and v.reviewer and v.reviewer not in (v.collected_by, v.owner):
				ev_ok += 1
		last = frappe.get_all("GRC Compliance Monitoring Run", filters={"requirement": r.name, "status": ["in", ["Passed", "Failed", "Overdue"]]},
			fields=["status", "due_on"], order_by="due_on desc", limit=1)
		mon = f"{_(last[0].status)} ({frappe.format(last[0].due_on, 'Date')})" if last else ""
		for o in doc.obligations or [None]:
			clause = (o.clause_ref if o else "") or ""
			tests = [t for t in doc.tests if not clause or not t.clause_ref or t.clause_ref == clause]
			passed = sum(1 for t in tests if t.result == "Passed" and t.signed_off)
			rows.append({"requirement": r.name, "title": r.title, "regulator": r.regulator, "circular_ref": r.circular_ref,
				"clause_ref": clause, "obligation": (o.obligation if o else _("No obligations captured")), "control": o.control if o else None,
				"obligation_status": o.status if o else "", "changes": changes, "tests": f"{passed}/{len(tests)}",
				"evidence": f"{ev_ok}/{ev_total}", "monitoring": mon, "stage": r.stage,
				"traced": 1 if (o and o.control and o.status == "Validated" and tests and passed == len(tests) and ev_total and ev_ok == ev_total and last and last[0].status == "Passed") else 0})
	cols = [
		{"fieldname": "requirement", "label": _("Requirement"), "fieldtype": "Link", "options": "GRC Compliance Requirement", "width": 130},
		{"fieldname": "regulator", "label": _("Regulator"), "fieldtype": "Link", "options": "GRC Regulator", "width": 90},
		{"fieldname": "circular_ref", "label": _("Circular"), "fieldtype": "Data", "width": 110},
		{"fieldname": "clause_ref", "label": _("Clause"), "fieldtype": "Data", "width": 80},
		{"fieldname": "obligation", "label": _("Obligation"), "fieldtype": "Data", "width": 260},
		{"fieldname": "control", "label": _("Control"), "fieldtype": "Link", "options": "GRC Control", "width": 110},
		{"fieldname": "obligation_status", "label": _("Obligation status"), "fieldtype": "Data", "width": 110},
		{"fieldname": "changes", "label": _("Changes"), "fieldtype": "Data", "width": 160},
		{"fieldname": "tests", "label": _("Tests signed off"), "fieldtype": "Data", "width": 100},
		{"fieldname": "evidence", "label": _("Evidence verified"), "fieldtype": "Data", "width": 110},
		{"fieldname": "monitoring", "label": _("Last monitoring"), "fieldtype": "Data", "width": 140},
		{"fieldname": "stage", "label": _("Stage"), "fieldtype": "Data", "width": 100},
		{"fieldname": "traced", "label": _("Fully traced"), "fieldtype": "Check", "width": 90},
	]
	traced = sum(r["traced"] for r in rows)
	summary = [{"label": _("Obligations"), "value": len(rows), "indicator": "blue"},
		{"label": _("Fully traced to evidence and monitoring"), "value": traced, "indicator": "green" if rows and traced == len(rows) else "orange"}]
	return cols, rows, None, None, summary
