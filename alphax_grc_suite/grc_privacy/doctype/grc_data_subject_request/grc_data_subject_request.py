# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, cint, getdate, nowdate

from alphax_grc_suite.utils.scoring import settings


class GRCDataSubjectRequest(Document):
	def validate(self):
		self.due_date = add_days(getdate(self.received_on), cint(settings().dsr_days))
		if self.status == "Extended":
			if not self.extended_due_date:
				frappe.throw(_("Set the extended due date and record the reason in the response summary."))
			if getdate(self.extended_due_date) <= getdate(self.due_date):
				frappe.throw(_("The extended due date must be after the original due date."))
		if self.status in ("In Progress", "Completed") and not self.identity_verified:
			frappe.throw(_("Verify the requester's identity before processing the request."))
		if self.status in ("Completed", "Rejected"):
			if not (self.response_summary or "").strip():
				frappe.throw(_("Record the response given to the data subject."))
			self.completed_on = self.completed_on or nowdate()
		deadline = getdate(self.extended_due_date) if self.status == "Extended" and self.extended_due_date else getdate(self.due_date)
		self.is_overdue = int(self.status not in ("Completed", "Rejected") and deadline < getdate())
