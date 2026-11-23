# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import nowdate

from alphax_grc_suite.utils.scoring import level_value, rating_for


class GRCDPIA(Document):
	def validate(self):
		il, ii = level_value("GRC Likelihood Level", self.likelihood), level_value("GRC Impact Level", self.impact)
		self.inherent_score = il * ii
		self.inherent_rating = rating_for(self.inherent_score)
		rl = level_value("GRC Likelihood Level", self.residual_likelihood) or il
		ri = level_value("GRC Impact Level", self.residual_impact) or ii
		if rl > il or ri > ii:
			frappe.throw(_("Residual likelihood/impact cannot exceed the inherent values."))
		self.residual_score = rl * ri
		self.residual_rating = rating_for(self.residual_score)
		self.prior_consultation_required = int(self.residual_rating in ("High", "Critical") and self.decision != "Do Not Proceed")
		if self.status == "Completed":
			if not self.decision:
				frappe.throw(_("Record the decision before completing the impact assessment."))
			if not self.dpo_consulted:
				frappe.throw(_("Consult the data protection officer before completing the impact assessment."))
			if self.decision == "Proceed with Conditions" and not (self.conditions or "").strip():
				frappe.throw(_("List the conditions for proceeding."))
			if self.has_value_changed("status"):
				self.decided_by = frappe.session.user
				self.decision_date = nowdate()

	def on_update(self):
		if self.status != "Completed" or not self.has_value_changed("status"):
			return
		frappe.db.set_value("GRC Processing Activity", self.processing_activity, "dpia_status", "Completed")
		from alphax_grc_suite.utils.ledger import record

		record("DPIA Decided", self.doctype, self.name, self.inherent_rating, f"{self.decision} / residual {self.residual_rating}",
			self.title, {"prior_consultation_required": self.prior_consultation_required})
		if self.prior_consultation_required:
			frappe.msgprint(_("Residual risk is {0}: consult SDAIA before starting this processing.").format(self.residual_rating),
				indicator="orange", title=_("Prior consultation"))
