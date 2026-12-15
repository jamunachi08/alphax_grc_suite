# Copyright (c) 2026, Neotec Integrated Solutions

from frappe.model.document import Document

from alphax_grc_suite.internal_audit import workpaper


class GRCAuditWorkpaper(Document):
	def validate(self):
		workpaper.validate(self)

	def on_update(self):
		workpaper.on_update(self)
