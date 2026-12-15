# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document

from alphax_grc_suite.internal_audit import qa


class GRCQAReview(Document):
	def validate(self):
		if self.review_type != "Periodic Self-Assessment" and not self.engagement:
			frappe.throw(_("Choose the engagement under review."))
		if self.is_new() and not self.lines:
			qa.run(self)
		if not self.reviewer:
			self.reviewer = frappe.session.user
		qa.score(self)
		before = self.get_doc_before_save() if not self.is_new() else None
		if self.status == "Completed" and (not before or before.status != "Completed"):
			pending = [l.standard for l in self.lines if not (l.result or l.auto_result)]
			if pending:
				frappe.throw(_("Give a result for every standard before completing: {0}").format(", ".join(pending[:15])))
		if self.status == "CAE Approved" and before and before.status != "CAE Approved" and not self.cae_approved_on:
			frappe.throw(_("Use the CAE Approve button."))
