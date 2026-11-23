# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class GRCRequirement(Document):
	def autoname(self):
		self.name = requirement_name(self.framework, self.ref_id)

	def validate(self):
		self.ref_id = (self.ref_id or "").strip()
		if self.parent_requirement:
			parent_fw = frappe.db.get_value("GRC Requirement", self.parent_requirement, "framework")
			if parent_fw and parent_fw != self.framework:
				frappe.throw(_("Parent requirement belongs to a different framework."))
			if self.parent_requirement == self.name:
				frappe.throw(_("A requirement cannot be its own parent."))


def requirement_name(framework, ref_id):
	return f"{framework} {str(ref_id).strip()}"
