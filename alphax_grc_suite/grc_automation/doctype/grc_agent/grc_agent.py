# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document


class GRCAgent(Document):
	def validate(self):
		if (self.max_actions or 0) < 1 or self.max_actions > 500:
			frappe.throw(_("The action limit must be between 1 and 500."))

	@frappe.whitelist()
	def run_now(self):
		if not set(frappe.get_roles()) & {"GRC Manager", "System Manager"}:
			frappe.throw(_("Only a GRC Manager can run agents."), frappe.PermissionError)
		from alphax_grc_suite.agents.engine import run_agent

		return run_agent(self.name, f"Manual ({frappe.session.user})").name
