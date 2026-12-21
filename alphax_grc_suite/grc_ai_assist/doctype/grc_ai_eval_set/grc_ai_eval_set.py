# Copyright (c) 2026, Neotec Integrated Solutions

import json

import frappe
from frappe import _
from frappe.model.document import Document


class GRCAIEvalSet(Document):
	def validate(self):
		for c in self.cases:
			try:
				ctx = json.loads(c.context_json or "")
			except ValueError:
				frappe.throw(_("Case {0}: the data must be valid JSON.").format(c.idx))
			if not isinstance(ctx, dict):
				frappe.throw(_("Case {0}: the data must be a JSON object, one key per section the skill reads.").format(c.idx))
			if c.check_type != "AI judge" and not (c.expected or "").strip():
				frappe.throw(_("Case {0}: give the expected value for the {1} check.").format(c.idx, _(c.check_type)))
			if not c.title:
				c.title = _("Case {0}").format(c.idx)
