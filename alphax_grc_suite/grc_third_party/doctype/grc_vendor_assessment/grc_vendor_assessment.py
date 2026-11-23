# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, flt, getdate

ANSWER = {"Yes": 1.0, "Partial": 0.5, "No": 0.0}


class GRCVendorAssessment(Document):
	def validate(self):
		if not self.responses and self.template:
			self.load_questions()
		total = got = 0.0
		for r in self.responses:
			if r.answer in ANSWER:
				total += flt(r.weight)
				got += flt(r.weight) * ANSWER[r.answer]
		self.score_pct = round(got * 100 / total, 1) if total else 0
		s = self.score_pct
		self.result_tier = "Low" if s >= 85 else "Medium" if s >= 70 else "High" if s >= 50 else "Critical"
		if self.status == "Completed":
			unanswered = [r.idx for r in self.responses if not r.answer]
			if unanswered:
				frappe.throw(_("Answer all questions before completing (rows {0}).").format(", ".join(map(str, unanswered[:10]))))

	def load_questions(self):
		tpl = frappe.get_doc("GRC Questionnaire Template", self.template)
		self.set("responses", [])
		for q in tpl.questions:
			self.append("responses", {"section": q.section, "question": q.question, "weight": q.weight})

	def on_update(self):
		if self.status != "Completed":
			return
		tp = frappe.get_doc("GRC Third Party", self.third_party)
		tp.assessment_score = self.score_pct
		tp.last_assessed_on = self.assessment_date
		tp.next_assessment_due = None
		tp.compute_risk()
		tp.flags.ignore_permissions = True
		tp.save()
		if self.result_tier in ("High", "Critical") and not frappe.db.exists(
			"GRC Finding", {"source_doctype": self.doctype, "source_name": self.name}
		):
			frappe.get_doc({
				"doctype": "GRC Finding",
				"title": _("Third party {0} scored {1}% ({2} risk)").format(self.third_party, self.score_pct, self.result_tier),
				"severity": "High" if self.result_tier == "Critical" else "Medium",
				"source_type": "Vendor Assessment", "source_doctype": self.doctype, "source_name": self.name,
				"condition": self.recommendation or _("Answers marked No/Partial need remediation commitments."),
				"finding_owner": tp.relationship_owner,
			}).insert(ignore_permissions=True)
