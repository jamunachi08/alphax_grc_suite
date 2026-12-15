# Copyright (c) 2026, Neotec Integrated Solutions
"""Follow-up: closure on verified evidence, extensions tracked, recommendations recorded."""

import frappe
from frappe import _
from frappe.utils import cint, getdate


def on_action_validate(doc, method=None):
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if doc.due_date and not doc.original_due_date:
		doc.original_due_date = doc.due_date
	if before and before.due_date and doc.due_date and getdate(doc.due_date) > getdate(before.due_date):
		if not (doc.extension_reason or "").strip():
			frappe.throw(_("Give a reason for extending the due date."))
		doc.extension_count = cint(doc.extension_count) + 1
	is_audit = doc.reference_doctype == "GRC Finding" and doc.reference_name and frappe.db.get_value("GRC Finding", doc.reference_name, "engagement")
	if is_audit and doc.status == "Closed" and before and before.status != "Closed":
		if doc.closure_evidence_review != "Sufficient":
			frappe.throw(_("Internal audit findings close on verified evidence: set Closure Evidence Review to Sufficient first."))
		if doc.verified_by and doc.verified_by == doc.action_owner:
			frappe.throw(_("The person verifying closure cannot be the action owner."))
	if doc.closure_recommendation and not (doc.recommendation_reason or "").strip():
		frappe.throw(_("Explain the closure recommendation."))
