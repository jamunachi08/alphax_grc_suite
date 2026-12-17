# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class GRCSecurityObjective(Document):
	def validate(self):
		self.progress = max(0, min(100, flt(self.progress)))
		if self.status == "Achieved":
			self.progress = 100
		if self.kri:
			v = frappe.db.get_value("GRC KRI", self.kri, "current_value")
			if v is not None:
				self.current_value = str(v)
