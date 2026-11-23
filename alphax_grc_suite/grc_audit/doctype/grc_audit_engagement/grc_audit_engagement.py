# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate

from alphax_grc_suite.utils.scoring import OPEN_FINDING


class GRCAuditEngagement(Document):
	def validate(self):
		if self.start_date and self.end_date and getdate(self.start_date) > getdate(self.end_date):
			frappe.throw(_("Start date must be before end date."))
		if not self.is_new():
			base = {"source_doctype": self.doctype, "source_name": self.name}
			self.finding_count = frappe.db.count("GRC Finding", base)
			self.open_findings = frappe.db.count("GRC Finding", dict(base, status=("in", OPEN_FINDING)))
		if self.status == "Closed" and not self.opinion:
			frappe.throw(_("Record an overall opinion before closing the engagement."))

	@frappe.whitelist()
	def raise_finding(self, title, severity, condition=None, requirement=None, control=None):
		f = frappe.get_doc({
			"doctype": "GRC Finding", "title": title, "severity": severity, "source_type": "Audit",
			"source_doctype": self.doctype, "source_name": self.name, "framework": self.framework,
			"requirement": requirement, "control": control, "condition": condition,
			"department": self.auditee_department,
		}).insert()
		return f.name
