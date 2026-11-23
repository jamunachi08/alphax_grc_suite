"""Deterministic finding priority (0-100).

raw = severity_weight x exposure x data x confidence x effort x overdue
Each factor is shown in `priority_basis` so the number can be explained line by line.
A floor keeps Critical findings at least 'High' and High findings at least 'Planned'.
"""

import frappe
from frappe.utils import cint, getdate

SEVERITY = {"Critical": 10, "High": 7, "Medium": 4, "Low": 1, "Observation": 0.5}
EXPOSURE = {"Internal Only": 1.0, "Partner Facing": 1.3, "Internet Facing": 1.6}
CONFIDENCE = {"Observed": 1.0, "Partial": 0.6, "Inferred": 0.3}
EFFORT = {"Low": 0, "Medium": 1, "High": 2}
CEILING = 30.0
FLOOR = {"Critical": 50, "High": 25}


def band(score):
	return "Immediate" if score >= 75 else "High" if score >= 50 else "Planned" if score >= 25 else "Monitor"


def score_finding(doc):
	sev = SEVERITY.get(doc.severity, 4)
	exp = EXPOSURE.get(doc.exposure or "Internal Only", 1.0)
	rank = cint(frappe.db.get_value("GRC Data Classification", doc.data_sensitivity, "rank")) if doc.data_sensitivity else 0
	top = cint(frappe.db.sql("select max(`rank`) from `tabGRC Data Classification`")[0][0]) or 4
	data = 1.0 + 0.6 * rank / top if rank else 1.0
	conf = 0.7 + 0.3 * CONFIDENCE.get(doc.evidence_confidence or "Observed", 1.0)
	eff = 1.0 + 0.1 * EFFORT.get(doc.remediation_effort or "Medium", 1)
	overdue = 1.2 if (doc.due_date and getdate(doc.due_date) < getdate() and doc.status not in ("Closed", "Risk Accepted")) else 1.0
	raw = sev * exp * data * conf * eff * overdue
	score = min(100, int(round(raw * 100 / CEILING)))
	score = max(score, FLOOR.get(doc.severity, 0))
	basis = (f"severity {sev} x exposure {exp} x data {data:.2f} x confidence {conf:.2f} x effort {eff:.1f}"
		f" x overdue {overdue} = {raw:.2f} -> {score}/100 (ceiling {CEILING:g})")
	return score, band(score), basis
