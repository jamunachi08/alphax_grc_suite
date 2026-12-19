# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, nowdate


class GRCRegulatorySubmission(Document):
	def validate(self):
		if self.status in ("Submitted", "Acknowledged", "Rejected"):
			if not self.submitted_on:
				frappe.throw(_("Enter the submission date."))
			if not self.submitted_by:
				self.submitted_by = frappe.session.user
		if self.status == "Acknowledged" and not (self.receipt or self.reference_no):
			frappe.throw(_("Attach the regulator's receipt or enter its reference number."))
		self.is_overdue = 1 if (self.status == "Planned" and self.due_date and getdate(self.due_date) < getdate(nowdate())) else 0
