# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, nowdate


class GRCKRI(Document):
	def validate(self):
		worse_high = self.direction != "Lower is Worse"
		if worse_high and flt(self.red_threshold) < flt(self.amber_threshold):
			frappe.throw(_("For 'Higher is Worse', Red must be greater than or equal to Amber."))
		if not worse_high and flt(self.red_threshold) > flt(self.amber_threshold):
			frappe.throw(_("For 'Lower is Worse', Red must be less than or equal to Amber."))
		for row in self.readings:
			row.status = self.status_for(row.value)
		if self.readings:
			latest = sorted(self.readings, key=lambda r: (str(r.reading_date), r.idx))[-1]
			self.current_value, self.current_status, self.last_measured_on = latest.value, latest.status, latest.reading_date

	def status_for(self, value):
		v, a, r = flt(value), flt(self.amber_threshold), flt(self.red_threshold)
		if self.direction == "Lower is Worse":
			return "Red" if v <= r else "Amber" if v <= a else "Green"
		return "Red" if v >= r else "Amber" if v >= a else "Green"

	def record(self, value, note=None, reading_date=None):
		self.append("readings", {"reading_date": reading_date or nowdate(), "value": value, "note": note})
		self.save(ignore_permissions=True)
