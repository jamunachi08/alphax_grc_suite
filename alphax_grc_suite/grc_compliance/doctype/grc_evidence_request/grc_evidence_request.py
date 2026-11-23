# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe.desk.form.assign_to import add as assign
from frappe.model.document import Document
from frappe.utils import getdate


class GRCEvidenceRequest(Document):
	def validate(self):
		if self.evidence and self.status == "Open":
			self.status = "Submitted"
		self.is_overdue = int(self.status == "Open" and getdate(self.due_date) < getdate())

	def after_insert(self):
		if self.assigned_to:
			try:
				assign({"assign_to": [self.assigned_to], "doctype": self.doctype, "name": self.name,
					"description": self.title, "date": self.due_date})
			except Exception:
				frappe.log_error(title="GRC evidence request assignment failed")
