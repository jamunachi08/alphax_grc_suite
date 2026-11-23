# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

from alphax_grc_suite.utils.scoring import clear_settings_cache


class GRCSettings(Document):
	def validate(self):
		if not (self.medium_from < self.high_from < self.critical_from):
			frappe.throw(_("Rating bands must increase: Medium < High < Critical."))
		total = flt(self.w_assessment) + flt(self.w_evidence) + flt(self.w_findings) + flt(self.w_policies)
		if abs(total - 100) > 0.01:
			frappe.throw(_("Readiness weights must total 100 (currently {0}).").format(total))

	def on_update(self):
		clear_settings_cache()
