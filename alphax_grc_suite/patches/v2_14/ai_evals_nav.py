# Copyright (c) 2026, Neotec Integrated Solutions
"""2.14: add AI test sets and evaluation runs to the GRC workspace and every GRC module sidebar (forced, so a site clock ahead of the
release date cannot skip it), then reapply the optional-Trust cleanup and the brand title."""

import os

import frappe


def execute():
	frappe.reload_doc("grc_setup", "workspace", "grc", force=True)
	if frappe.db.exists("DocType", "Workspace Sidebar"):
		app = frappe.get_app_path("alphax_grc_suite")
		for mod in sorted(os.listdir(app)):
			sb = os.path.join(app, mod, "sidebar")
			if mod.startswith("grc_") and os.path.isdir(sb):
				for name in os.listdir(sb):
					if os.path.isfile(os.path.join(sb, name, name + ".json")):
						try:
							frappe.reload_doc(mod, "sidebar", name, force=True)
						except Exception:
							frappe.log_error(title=f"Sidebar reload skipped: {mod}/{name}")
	from alphax_grc_suite.setup.install import _optional_trust_sidebar
	from alphax_grc_suite.utils.brand import apply_to_desk

	_optional_trust_sidebar()
	apply_to_desk()
