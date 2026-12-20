# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe.model.document import Document


class GRCAgentRun(Document):
	pass


@frappe.whitelist()
def decide(run, step, approve, note=None):
	from alphax_grc_suite.agents.engine import decide as _decide

	return _decide(run, step, frappe.utils.cint(approve), note)
