# Copyright (c) 2026, Neotec Integrated Solutions
"""Append-only trail for regulatory requirements: rows are written by the system and never changed or deleted."""

import frappe
from frappe import _
from frappe.model.document import Document


class GRCComplianceAuditEvent(Document):
	def validate(self):
		if not self.is_new():
			frappe.throw(_("Audit events cannot be changed."))

	def on_trash(self):
		frappe.throw(_("Audit events cannot be deleted."))
