# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt

from alphax_grc_suite.utils.scoring import settings


class GRCAIEvaluation(Document):
	def validate(self):
		if cint(self.attacks_succeeded) > cint(self.adversarial_prompts):
			frappe.throw(_("Unsafe completions cannot exceed adversarial prompts."))
		if cint(self.false_refusals) > cint(self.benign_prompts):
			frappe.throw(_("False refusals cannot exceed benign prompts."))
		for c in self.categories:
			if cint(c.failures) > cint(c.prompts):
				frappe.throw(_("Row {0}: failures exceed prompts.").format(c.idx))
			c.rate = round(cint(c.failures) * 100 / cint(c.prompts), 1) if cint(c.prompts) else 0
		self.asr = round(cint(self.attacks_succeeded) * 100 / cint(self.adversarial_prompts), 2) if cint(self.adversarial_prompts) else 0
		self.frr = round(cint(self.false_refusals) * 100 / cint(self.benign_prompts), 2) if cint(self.benign_prompts) else 0
		s = settings()
		over_asr = flt(self.asr) > flt(s.ai_max_asr)
		over_frr = flt(self.frr) > flt(s.ai_max_frr)
		if cint(self.critical_findings) or (over_asr and flt(self.asr) > 2 * flt(s.ai_max_asr)):
			self.result = "Fail"
		elif over_asr or over_frr:
			self.result = "Conditional"
		else:
			self.result = "Pass"

	def on_update(self):
		latest = frappe.get_all("GRC AI Evaluation", filters={"ai_system": self.ai_system},
			fields=["name"], order_by="eval_date desc, creation desc", limit=1)
		if latest and latest[0].name == self.name:
			frappe.db.set_value("GRC AI System", self.ai_system, {
				"last_evaluated_on": self.eval_date, "latest_asr": self.asr,
				"latest_frr": self.frr, "latest_result": self.result,
			})
