# Copyright (c) 2026, Neotec Integrated Solutions
"""Incident routing to internal audit and independent validation of the resolution."""

import frappe
from frappe import _
from frappe.desk.form.assign_to import add as assign
from frappe.utils import now_datetime


def on_validate(doc, method=None):
	if doc.is_new() and not doc.reported_by:
		doc.reported_by = frappe.session.user
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if doc.status == "Closed" and (not before or before.status != "Closed") and doc.route_to_internal_audit:
		if not (doc.resolution_report or "").strip():
			frappe.throw(_("Write the resolution report before closing."))
		if not doc.resolution_validated_on:
			frappe.throw(_("Internal audit must validate the resolution before this incident closes."))


def on_update(doc, method=None):
	before = doc.get_doc_before_save()
	if doc.route_to_internal_audit and doc.assigned_auditor and (not before or before.assigned_auditor != doc.assigned_auditor):
		try:
			assign({"assign_to": [doc.assigned_auditor], "doctype": doc.doctype, "name": doc.name, "description": _("Incident routed to internal audit: {0}").format(doc.title)})
		except Exception:
			pass


@frappe.whitelist()
def validate_resolution(incident, note=None):
	doc = frappe.get_doc("GRC Incident", incident)
	from alphax_grc_suite.internal_audit import IA_MANAGERS, has_any

	if not has_any(IA_MANAGERS | {"Internal Auditor"}):
		frappe.throw(_("Only internal audit validates incident resolutions."), frappe.PermissionError)
	if frappe.session.user in (doc.incident_lead, doc.reported_by):
		frappe.throw(_("The validator must be independent of the incident lead and reporter."))
	if not (doc.resolution_report or "").strip():
		frappe.throw(_("There is no resolution report to validate."))
	doc.db_set({"resolution_validated_by": frappe.session.user, "resolution_validated_on": now_datetime()})
	if note:
		doc.add_comment("Comment", _("Resolution validated: {0}").format(note))
	return True
