# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class GRCLikelihoodLevel(Document):
	def validate(self):
		if not 1 <= (self.level or 0) <= 10:
			frappe.throw(_("Level must be between 1 and 10."))
