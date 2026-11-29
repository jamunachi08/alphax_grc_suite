# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, cint, getdate

from alphax_grc_suite.utils.permissions import is_grc_manager


class GRCContinuityPlan(Document):
	def validate(self):
		if self.status == "Approved" and self.has_value_changed("status"):
			if not self.team or not self.steps:
				frappe.throw(_("A plan needs a recovery team and recovery steps before approval."))
			if not is_grc_manager() and frappe.session.user != self.plan_owner:
				frappe.throw(_("The plan owner or a GRC Manager approves the plan."))
			self.approved_by = frappe.session.user
		if self.last_tested_on:
			self.next_test_due = add_months(getdate(self.last_tested_on), cint(self.test_frequency_months) or 12)
		if self.bia:
			rto = frappe.db.get_value("GRC Business Impact Analysis", self.bia, "rto_hours") or 0
			total = sum(cint(s.target_minutes) for s in self.steps if s.phase in ("Activate", "Respond", "Recover"))
			if rto and total > rto * 60:
				frappe.msgprint(_("Recovery steps add up to {0} minutes, longer than the BIA RTO of {1} hours.").format(total, rto),
					indicator="orange", alert=True)
