# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document


class GRCFramework(Document):
	def validate(self):
		self.framework_code = (self.framework_code or "").strip()
		if not self.is_new():
			self.requirement_count = frappe.db.count(
				"GRC Requirement", {"framework": self.name, "is_group": 0}
			)

	def on_trash(self):
		frappe.db.delete("GRC Requirement", {"framework": self.name})
