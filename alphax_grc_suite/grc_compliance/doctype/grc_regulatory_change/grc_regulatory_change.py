# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document


class GRCRegulatoryChange(Document):
	def validate(self):
		from frappe.utils import date_diff, nowdate

		self.days_to_effective = date_diff(self.effective_on, nowdate()) if self.effective_on else None
		if not self.is_new():
			self.open_actions = frappe.db.count("GRC Action", {"reference_doctype": self.doctype, "reference_name": self.name,
				"status": ["not in", ["Closed", "Cancelled"]]})
		if self.status == "Implemented" and self.open_actions:
			frappe.throw(_("{0} action(s) are still open.").format(self.open_actions))

	@frappe.whitelist()
	def create_actions(self):
		made = 0
		for r in self.impacts:
			target = r.control or r.policy or r.framework or r.impact_type
			if frappe.db.exists("GRC Action", {"reference_doctype": self.doctype, "reference_name": self.name, "title": ["like", f"%{target}%"]}):
				continue
			frappe.get_doc({"doctype": "GRC Action", "title": f"{self.regulator or ''} change: update {target}"[:140].strip(),
				"reference_doctype": self.doctype, "reference_name": self.name, "action_type": "Preventive",
				"action_owner": self.change_owner, "due_date": self.effective_on, "description": r.description,
				"priority": self.impact_level or "Medium"}).insert()
			made += 1
		if made and self.status in ("New", "Assessing"):
			self.status = "Actions Planned"
		self.save()
		return made
