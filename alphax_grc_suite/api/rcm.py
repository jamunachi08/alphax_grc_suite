# Copyright (c) 2026, Neotec Integrated Solutions
"""Regulatory requirement actions. Each action loads the saved record, so a stale browser copy never overwrites it."""

import frappe
from frappe import _

ACTIONS = ("advance", "send_back", "approve_not_applicable", "certify_closure", "reopen", "apply_concurrence_template",
	"record_signoff", "sign_off_test", "create_monitoring_run")


@frappe.whitelist()
def action(name, method, args=None):
	if method not in ACTIONS:
		frappe.throw(_("Unknown action."))
	doc = frappe.get_doc("GRC Compliance Requirement", name)
	doc.check_permission("read")
	args = frappe.parse_json(args) if isinstance(args, str) else (args or {})
	return getattr(doc, method)(**args)


@frappe.whitelist()
def from_regulatory_change(name):
	"""Start a requirement from a circular recorded in the regulatory watch."""
	rc = frappe.get_doc("GRC Regulatory Change", name)
	rc.check_permission("read")
	reg = rc.get("regulator_link") or (rc.regulator if rc.regulator and frappe.db.exists("GRC Regulator", rc.regulator) else None)
	doc = frappe.get_doc({"doctype": "GRC Compliance Requirement", "title": rc.title[:140], "title_ar": rc.title_ar,
		"regulator": reg, "regulatory_change": rc.name, "issue_date": rc.published_on, "effective_date": rc.effective_on,
		"due_date": rc.effective_on, "requirement_owner": rc.change_owner or frappe.session.user, "client": rc.client,
		"risk_rating": rc.impact_level or "Medium", "summary": rc.summary, "circular_file": rc.attachment})
	if not reg:
		doc.flags.ignore_mandatory = True
	doc.insert()
	return doc.name
