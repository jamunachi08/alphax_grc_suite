# Copyright (c) 2026, Neotec Integrated Solutions

import json

import frappe
from frappe import _
from frappe.model.document import Document


class GRCAIAutomation(Document):
	def validate(self):
		from alphax_grc_suite.ai.automation import PROTECTED, WRITABLE_TYPES

		scheduled = self.trigger in ("Daily", "Weekly")
		if not self.reference_doctype and not (scheduled and self.handler == "Send Digest"):
			frappe.throw(_("Choose the record type this automation works on."))
		if self.reference_doctype:
			meta = frappe.get_meta(self.reference_doctype)
			if meta.istable or meta.issingle:
				frappe.throw(_("Automations work on ordinary record types, not child tables or settings."))
			for m in self.mappings:
				df = meta.get_field(m.target_field)
				if not df:
					frappe.throw(_("Row {0}: {1} has no field {2}.").format(m.idx, self.reference_doctype, m.target_field))
				if m.target_field in PROTECTED or df.fieldtype not in WRITABLE_TYPES or df.permlevel or df.read_only:
					frappe.throw(_("Row {0}: the AI may not write {1}. Status, approvals, ownership, read-only and table fields are protected.").format(m.idx, df.label or m.target_field))
			for f in [x.strip() for x in (self.watch_fields or "").split(",") if x.strip()]:
				if not meta.get_field(f):
					frappe.throw(_("{0} has no field {1}.").format(self.reference_doctype, f))
			if self.dedupe_field and not meta.get_field(self.dedupe_field):
				frappe.throw(_("{0} has no field {1}.").format(self.reference_doctype, self.dedupe_field))
		if (self.condition or "").strip():
			try:
				compile(self.condition, "<condition>", "eval")
			except SyntaxError as e:
				frappe.throw(_("The condition is not a valid expression: {0}").format(e.msg))
		if (self.schedule_filters or "").strip():
			try:
				json.loads(self.schedule_filters)
			except ValueError:
				frappe.throw(_("Records to review must be valid JSON."))
		if self.handler == "Create Actions" and self.reference_doctype != "GRC Finding":
			frappe.throw(_("Creating actions works on findings only."))
		if not self.enabled:
			self.paused = 0

	def on_update(self):
		from alphax_grc_suite.ai.automation import clear_cache

		clear_cache()

	def on_trash(self):
		from alphax_grc_suite.ai.automation import clear_cache

		clear_cache()
