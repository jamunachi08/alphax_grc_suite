# Copyright (c) 2026, Neotec Integrated Solutions
"""Repair sites where GRC Settings was saved after 2.12.1 or 2.13 and before 2.14: the new switches were stored as off
because the form showed them empty. Switch on the ones whose default is on and that are still off, once."""

import frappe

ON_BY_DEFAULT = ("ai_automation_enabled", "ai_injection_guard", "ia_auto_draft", "ia_auto_draft_ai")
NUMBERS = {"ai_automation_daily_cap": 500, "ai_breaker_failures": 3, "ai_breaker_minutes": 5, "ia_auto_draft_min": 1}


def execute():
	meta = frappe.get_meta("GRC Settings")
	for f in ON_BY_DEFAULT:
		if meta.has_field(f) and str(frappe.db.get_single_value("GRC Settings", f) or "0") == "0":
			frappe.db.set_single_value("GRC Settings", f, 1)
	for f, v in NUMBERS.items():
		if meta.has_field(f) and not frappe.db.get_single_value("GRC Settings", f):
			frappe.db.set_single_value("GRC Settings", f, v)
	from alphax_grc_suite.setup.install import _single_defaults

	_single_defaults()
