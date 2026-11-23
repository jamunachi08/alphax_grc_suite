# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class GRCAuditPlan(Document):
	def validate(self):
		self.total_days = sum(flt(r.planned_days) for r in self.items)

	@frappe.whitelist()
	def create_engagements(self):
		created = 0
		for row in self.items:
			if row.engagement:
				continue
			eng = frappe.get_doc({
				"doctype": "GRC Audit Engagement",
				"title": f"{self.plan_year} {row.quarter or ''} {row.auditable_area}".replace("  ", " ").strip(),
				"audit_plan": self.name,
				"framework": row.framework,
				"audit_type": "Internal",
			}).insert()
			row.engagement = eng.name
			created += 1
		self.save()
		return created
