# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class GRCAuditRiskFactor(Document):
	def validate(self):
		if flt(self.weight) <= 0:
			frappe.throw(_("Weight must be greater than zero."))
