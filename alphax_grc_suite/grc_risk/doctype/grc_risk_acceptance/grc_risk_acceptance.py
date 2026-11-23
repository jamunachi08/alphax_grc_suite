# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, getdate

from alphax_grc_suite.utils.permissions import is_grc_manager


class GRCRiskAcceptance(Document):
	def validate(self):
		self.residual_score = frappe.db.get_value("GRC Risk", self.risk, "residual_score")
		if getdate(self.valid_until) <= getdate():
			frappe.throw(_("Valid Until must be in the future."))
		if getdate(self.valid_until) > add_months(getdate(), 12):
			frappe.throw(_("Risk acceptances may not exceed 12 months; renew them instead."))

	def before_submit(self):
		if not is_grc_manager():
			frappe.throw(_("Only a GRC Manager can approve a risk acceptance."), frappe.PermissionError)
		if frappe.session.user == self.requested_by and frappe.session.user != "Administrator":
			frappe.throw(_("The requester cannot approve their own acceptance."))
		self.status = "Approved"
		self.approved_by = frappe.session.user

	def on_submit(self):
		frappe.db.set_value("GRC Risk", self.risk, {"acceptance": self.name, "treatment": "Accept", "status": "Monitoring"})
		from alphax_grc_suite.utils.ledger import record

		record("Acceptance Approved", self.doctype, self.name, None, self.valid_until, self.risk_title,
			{"risk": self.risk, "residual_score": self.residual_score})

	def on_cancel(self):
		self.db_set("status", "Rejected")
		if frappe.db.get_value("GRC Risk", self.risk, "acceptance") == self.name:
			frappe.db.set_value("GRC Risk", self.risk, "acceptance", None)
