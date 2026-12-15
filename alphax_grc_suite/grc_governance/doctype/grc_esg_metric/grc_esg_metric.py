# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document


class GRCESGMetric(Document):
	def validate(self):
		from frappe.utils import flt

		if not self.readings:
			self.status, self.latest_value, self.latest_period = "No Data", None, None
			return
		last = sorted(self.readings, key=lambda r: r.period)[-1]
		self.latest_value, self.latest_period = last.value, last.period
		if not flt(self.target):
			self.status = "On Track"  # tracked without a target
		else:
			good = flt(last.value) <= flt(self.target) if self.direction == "Lower is Better" else flt(last.value) >= flt(self.target)
			self.status = "On Track" if good else "Off Track"
