# Copyright (c) 2026, Neotec Integrated Solutions
"""Replace the ERP product name in texts this app seeded. Only exact seeded values change; text users wrote is left alone."""

import frappe

SEEDED = [
	("GRC Assessment Template Question", "question_text",
		"Are SoD conflicts detected and remediated in ERP (SAP, Oracle, ERPNext) and financial systems?",
		"Are SoD conflicts detected and remediated in ERP (SAP, Oracle and others) and financial systems?"),
	("GRC Engagement Phase Checklist Item", "task_description",
		"Evidence Rules active for ERPNext-integrated controls", "Evidence Rules active for ERP-integrated controls"),
	("GRC KPI", "kpi_definition",
		"Target: >90%. Manual entry until ERPNext Asset patch-status integration is built.",
		"Target: >90%. Manual entry until ERP Asset patch-status integration is built."),
	("GRC Asset", "asset_name", "General ledger (ERPNext)", "General ledger (ERP)"),
	("GRC Asset", "asset_name", "Finance and grants ledger (ERPNext)", "Finance and grants ledger (ERP)"),
	("GRC Asset", "asset_name", "ERPNext production", "ERP production"),
	("GRC Risk Asset", "asset_name", "General ledger (ERPNext)", "General ledger (ERP)"),
	("GRC Risk Asset", "asset_name", "Finance and grants ledger (ERPNext)", "Finance and grants ledger (ERP)"),
	("GRC Risk Asset", "asset_name", "ERPNext production", "ERP production"),
]


def execute():
	for doctype, field, old, new in SEEDED:
		if frappe.db.has_column(doctype, field):
			frappe.db.sql(f"update `tab{doctype}` set `{field}` = %s where `{field}` = %s", (new, old))
