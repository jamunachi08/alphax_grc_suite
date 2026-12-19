# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document


class GRCComplianceMonitoringRun(Document):
	def validate(self):
		if self.status in ("Passed", "Failed"):
			if not self.performed_on:
				self.performed_on = frappe.utils.nowdate()
			if not self.performed_by:
				self.performed_by = frappe.session.user
			if not (self.result_notes or "").strip():
				frappe.throw(_("Record the result before marking the run {0}.").format(_(self.status)))
		before = self.get_doc_before_save()
		if before and before.status in ("Passed", "Failed") and self.status != before.status:
			frappe.throw(_("A completed monitoring run cannot change result. Start a new run."))
		self._previous_status = before.status if before else None

	def on_update(self):
		from alphax_grc_suite.grc_compliance.doctype.grc_compliance_requirement.grc_compliance_requirement import on_monitoring_result

		on_monitoring_result(self, getattr(self, "_previous_status", None))
