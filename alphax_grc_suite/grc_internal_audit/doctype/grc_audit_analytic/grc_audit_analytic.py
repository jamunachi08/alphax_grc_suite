# Copyright (c) 2026, Neotec Integrated Solutions

import json

import frappe
from frappe import _
from frappe.model.document import Document


class GRCAuditAnalytic(Document):
	def validate(self):
		for f in ("population_filters", "exception_filters"):
			if self.get(f):
				try:
					json.loads(self.get(f))
				except Exception:
					frappe.throw(_("{0} must be valid JSON.").format(self.meta.get_label(f)))
