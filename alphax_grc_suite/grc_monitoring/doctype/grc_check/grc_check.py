# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import json

import frappe
from frappe import _
from frappe.model.document import Document

from alphax_grc_suite.monitoring.checks import REGISTRY


class GRCCheck(Document):
	def validate(self):
		self.check_code = (self.check_code or "").strip()
		if self.check_type == "Built-in":
			self.method = self.method or self.check_code
			if self.method not in REGISTRY:
				frappe.throw(_("Unknown built-in check {0}. Available: {1}").format(self.method, ", ".join(sorted(REGISTRY))))
			if not self.description:
				self.description = REGISTRY[self.method]["description"]
		elif self.check_type == "External":
			self.frequency = "Manual"
		else:
			if not self.target_doctype:
				frappe.throw(_("Target DocType is required for {0} checks.").format(self.check_type))
			if self.check_type == "Recent Record" and not self.date_field:
				frappe.throw(_("Date Field is required for Recent Record checks."))
			try:
				parsed = json.loads(self.filters_json or "[]")
			except ValueError as e:
				frappe.throw(_("Filters must be valid JSON: {0}").format(e))
			if not isinstance(parsed, (list, dict)):
				frappe.throw(_("Filters must be a JSON list or object."))

	@frappe.whitelist()
	def run_now(self):
		from alphax_grc_suite.monitoring.runner import run_now

		return run_now(self.name)
