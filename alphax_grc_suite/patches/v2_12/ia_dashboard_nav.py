# Copyright (c) 2026, Neotec Integrated Solutions
"""2.12.1: bring the Internal Audit Dashboard into the GRC workspace and the internal audit sidebar on existing sites.
A forced reload is used because a site whose clock runs ahead of the release date would otherwise skip the update."""

import frappe


def execute():
	frappe.reload_doc("grc_setup", "workspace", "grc", force=True)
	if frappe.db.exists("DocType", "Workspace Sidebar"):
		try:
			frappe.reload_doc("grc_internal_audit", "sidebar", "grc_internal_audit", force=True)
		except Exception:
			frappe.log_error(title="Internal audit sidebar reload skipped")
	from alphax_grc_suite.setup.install import _optional_trust_sidebar
	from alphax_grc_suite.utils.brand import apply_to_desk

	_optional_trust_sidebar()
	apply_to_desk()
