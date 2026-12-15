# Copyright (c) 2026, Neotec Integrated Solutions

from frappe.model.document import Document

from alphax_grc_suite.internal_audit import committee


class GRCBoardOversightItem(Document):
	def validate(self):
		committee.oversight_validate(self)
