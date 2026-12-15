# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document


class GRCContinuityInvocation(Document):
	def validate(self):
		from frappe.utils import flt, time_diff_in_hours

		if not self.invoked_by:
			self.invoked_by = frappe.session.user
		for r in self.log:
			r.logged_by = r.logged_by or frappe.session.user
		bia = frappe.db.get_value("GRC Continuity Plan", self.plan, "bia")
		if bia and frappe.get_meta("GRC Business Impact Analysis").has_field("rto_hours"):
			self.target_rto_hours = flt(frappe.db.get_value("GRC Business Impact Analysis", bia, "rto_hours"))
		if self.status == "Stood Down":
			if not self.stood_down_on:
				self.stood_down_on = frappe.utils.now_datetime()
			self.achieved_rto_hours = round(time_diff_in_hours(self.stood_down_on, self.invoked_on), 2)
			self.rto_met = 1 if self.target_rto_hours and self.achieved_rto_hours <= self.target_rto_hours else 0
			if not (self.lessons_learned or "").strip():
				frappe.throw(_("Record lessons learned before standing down."))
