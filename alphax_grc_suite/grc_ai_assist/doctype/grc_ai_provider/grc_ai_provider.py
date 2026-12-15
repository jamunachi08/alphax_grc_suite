# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document


class GRCAIProvider(Document):
	def validate(self):
		if self.provider_type != "Anthropic" and not self.base_url:
			frappe.throw(_("Base URL is required for {0} providers.").format(self.provider_type))
		if self.is_default:
			frappe.db.sql("update `tabGRC AI Provider` set is_default = 0 where name != %s", self.name)

	@frappe.whitelist()
	def test_connection(self):
		from alphax_grc_suite.ai import gateway

		text, usage = gateway.complete(self, "Reply with the single word OK.", "Connection test", json_mode=False)
		return {"reply": (text or "")[:200], "usage": usage}
