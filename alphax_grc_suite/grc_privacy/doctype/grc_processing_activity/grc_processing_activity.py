# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class GRCProcessingActivity(Document):
	def validate(self):
		high_risk = self.sensitive_data or self.large_scale or (
			self.cross_border and self.transfer_mechanism in (None, "", "Statutory Exception")
		)
		self.dpia_required = 1 if high_risk else 0
		if self.dpia_required and self.dpia_status in (None, "", "Not Required"):
			self.dpia_status = "Pending"
		if not self.dpia_required and not self.dpia_status:
			self.dpia_status = "Not Required"
		if self.cross_border and (not self.transfer_mechanism or self.transfer_mechanism == "Not Applicable"):
			frappe.throw(_("Select the transfer mechanism that makes the cross-border transfer lawful."))
		if self.legal_basis == "Legitimate Interest" and self.sensitive_data:
			frappe.throw(_("Legitimate interest cannot be relied on for sensitive personal data."))
