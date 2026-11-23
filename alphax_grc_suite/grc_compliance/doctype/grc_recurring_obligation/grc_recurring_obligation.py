# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import add_months, getdate, nowdate

STEP = {"Weekly": 0.25, "Monthly": 1, "Quarterly": 3, "Semi-Annually": 6, "Annually": 12, "Biennially": 24}


def next_after(date, frequency):
	from frappe.utils import add_days

	return add_days(getdate(date), 7) if frequency == "Weekly" else add_months(getdate(date), STEP[frequency])


class GRCRecurringObligation(Document):
	@frappe.whitelist()
	def mark_done(self, completed_on=None):
		self.last_completed_on = completed_on or nowdate()
		nxt = next_after(self.next_due, self.frequency)
		while getdate(nxt) <= getdate(self.last_completed_on):
			nxt = next_after(nxt, self.frequency)
		self.next_due = nxt
		self.save()
		self.add_comment("Info", f"Completed on {self.last_completed_on}; next due {self.next_due}")
		return self.next_due
