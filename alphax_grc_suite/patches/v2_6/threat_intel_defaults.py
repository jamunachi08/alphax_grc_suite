# Copyright (c) 2026, Neotec Integrated Solutions
"""Fill the new threat-intelligence settings with their defaults (single DocTypes do not apply defaults to new fields)."""

import frappe

DEFAULTS = {
	"ti_enabled": 1,
	"ti_kev_url": "https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json",
	"ti_epss_url": "https://api.first.org/data/v1/epss",
	"ti_attack_url": "https://raw.githubusercontent.com/mitre/cti/master/enterprise-attack/enterprise-attack.json",
	"ti_epss_p1": 0.1,
	"ti_kev_sla_override": 1,
}


def execute():
	frappe.reload_doc("grc_setup", "doctype", "grc_settings")
	# never configured (no feed URL yet): Check fields were stored as 0 on migrate, so apply every default
	fresh = not frappe.db.get_single_value("GRC Settings", "ti_kev_url")
	for field, value in DEFAULTS.items():
		if fresh or frappe.db.get_single_value("GRC Settings", field) in (None, ""):
			frappe.db.set_single_value("GRC Settings", field, value)
