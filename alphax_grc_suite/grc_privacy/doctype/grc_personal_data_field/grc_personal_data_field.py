# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe.model.document import Document


class GRCPersonalDataField(Document):
	def validate(self):
		if self.processing_activity and self.status in ("New", "Confirmed"):
			self.status = "Mapped"
		before = self.get_doc_before_save()
		if before and before.status != self.status:
			self.reviewer = frappe.session.user
