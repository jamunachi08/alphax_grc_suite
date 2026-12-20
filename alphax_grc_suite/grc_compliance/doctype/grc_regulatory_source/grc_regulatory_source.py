# Copyright (c) 2026, Neotec Integrated Solutions

import re

import frappe
from frappe import _
from frappe.model.document import Document


class GRCRegulatorySource(Document):
	def validate(self):
		if not (self.url or "").startswith("https://"):
			frappe.throw(_("Use an https address."))
		if self.link_pattern:
			try:
				re.compile(self.link_pattern)
			except re.error:
				frappe.throw(_("The link pattern is not a valid regular expression."))

	@frappe.whitelist()
	def scan_now(self):
		frappe.only_for(("System Manager", "GRC Manager", "GRC Compliance Head"))
		from alphax_grc_suite.compliance_scanner import scan_source

		return scan_source(self.name)
