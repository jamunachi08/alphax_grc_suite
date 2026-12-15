# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class GRCAuditProcedure(Document):
	def validate(self):
		if self.status == "Reviewed" and self.procedure_type != "Inquiry" and self.result == "Not Tested" and self.design_conclusion == "Not Assessed":
			frappe.throw(_("Record a result or design conclusion before marking the procedure reviewed."))
		if self.result in ("Effective with Exceptions", "Ineffective") and not cint(self.exceptions):
			frappe.throw(_("Record the number of exceptions."))
		if self.engagement and not self.due_date:
			self.due_date = frappe.db.get_value("GRC Audit Engagement", self.engagement, "fieldwork_end")

	def on_update(self):
		from alphax_grc_suite.internal_audit.engagement import refresh_progress

		refresh_progress(self.engagement)

	@frappe.whitelist()
	def create_control_test(self):
		if self.control_test:
			return self.control_test
		if not self.control:
			frappe.throw(_("Link the control first."))
		t = frappe.get_doc({"doctype": "GRC Control Test", "control": self.control, "engagement": self.engagement,
			"test_type": "Design Effectiveness" if self.procedure_type in ("Walkthrough", "Design Review") else "Operating Effectiveness",
			"tester": self.assigned_to or frappe.session.user, "procedure": self.steps, "population": self.population,
			"sample_size": self.sample_size}).insert()
		self.db_set("control_test", t.name)
		return t.name
