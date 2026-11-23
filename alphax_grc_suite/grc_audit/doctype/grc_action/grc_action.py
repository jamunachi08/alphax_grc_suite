# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.desk.form.assign_to import add as assign
from frappe.model.document import Document
from frappe.utils import getdate, nowdate


class GRCAction(Document):
	def validate(self):
		before = self.get_doc_before_save()
		if self.status == "Closed":
			if not (self.completion_notes or "").strip():
				frappe.throw(_("Completion notes are required to close an action."))
			if before and before.status != "Closed":
				if frappe.session.user == self.action_owner and self.priority in ("Critical", "High") 						and frappe.session.user != "Administrator":
					frappe.throw(_("High and Critical actions must be verified by someone other than the owner."))
				self.verified_by = frappe.session.user
				self.closed_on = nowdate()
		elif before and before.status == "Closed":
			self.verified_by = self.closed_on = None
		self.is_overdue = int(self.status in ("Open", "In Progress") and getdate(self.due_date) < getdate())

	def after_insert(self):
		try:
			assign({"assign_to": [self.action_owner], "doctype": self.doctype, "name": self.name,
				"description": self.title, "date": self.due_date, "priority": "High" if self.priority in ("Critical", "High") else "Medium"})
		except Exception:
			frappe.log_error(title="GRC action assignment failed")
