# Copyright (c) 2026, Neotec Integrated Solutions
"""2.13.1: realign the GRC workspace (equal-width shortcuts and cards in full rows of three, the two privacy cards merged,
shortcuts for the Internal Audit Dashboard and the AI Automation Centre). Forced, so a site clock ahead of the release
date cannot skip it."""

import frappe


def execute():
	frappe.reload_doc("grc_setup", "workspace", "grc", force=True)
	from alphax_grc_suite.setup.install import _optional_trust_sidebar
	from alphax_grc_suite.utils.brand import apply_to_desk

	_optional_trust_sidebar()
	apply_to_desk()
