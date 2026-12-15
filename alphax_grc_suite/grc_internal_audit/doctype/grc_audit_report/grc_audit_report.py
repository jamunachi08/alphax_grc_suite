# Copyright (c) 2026, Neotec Integrated Solutions

from frappe.model.document import Document

from alphax_grc_suite.internal_audit import reporting


class GRCAuditReport(Document):
	def validate(self):
		reporting.validate(self)
