# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

# Obligations are AlphaX summaries aligned to the EU AI Act risk tiers and the
# SDAIA AI Ethics Principles; they are a working checklist, not legal text.
OBLIGATIONS = {
	"Prohibited": [
		("EU AI Act Art. 5", "Use case falls in a prohibited practice. Stop deployment and obtain legal advice."),
	],
	"High": [
		("EU AI Act Art. 9", "Run a documented risk-management process across the whole AI lifecycle."),
		("EU AI Act Art. 10", "Govern training, validation and test data: lineage, quality criteria and bias checks."),
		("EU AI Act Art. 11", "Maintain technical documentation describing design, data, testing and limits."),
		("EU AI Act Art. 12", "Log system events automatically so decisions can be traced."),
		("EU AI Act Art. 13", "Give deployers clear instructions on capabilities, limits and correct use."),
		("EU AI Act Art. 14", "Design effective human oversight, including the ability to override or stop."),
		("EU AI Act Art. 15", "Test accuracy, robustness and cybersecurity, including adversarial testing."),
		("EU AI Act Art. 43", "Complete the conformity assessment before go-live."),
		("EU AI Act Art. 72", "Operate a post-deployment monitoring plan."),
		("EU AI Act Art. 73", "Define serious-incident reporting with severity thresholds."),
		("SDAIA Ethics: Fairness", "Assess outcomes for unfair discrimination across affected groups."),
		("SDAIA Ethics: Accountability", "Name an accountable owner and record approvals for each release."),
	],
	"Limited": [
		("EU AI Act Art. 50(1)", "Tell people they are interacting with an AI system."),
		("EU AI Act Art. 50(2)", "Mark AI-generated or manipulated content as such."),
		("SDAIA Ethics: Transparency", "Publish a plain-language explanation of what the system does."),
	],
	"Minimal": [
		("Voluntary code", "Record whether the organisation adopts a voluntary AI code of conduct."),
		("SDAIA Ethics: Reliability", "Keep basic quality checks and an owner for the system."),
	],
}
PRIVACY = [
	("Saudi PDPL", "Confirm a lawful basis and a RoPA entry for personal data used by the system."),
	("Saudi PDPL", "Run a data protection impact assessment where processing is high-risk."),
]


class GRCAISystem(Document):
	def validate(self):
		self.risk_class = self.override_class or self.classify()
		if self.override_class and not (self.override_reason or "").strip():
			frappe.throw(_("Explain why the calculated class is overridden."))
		if self.is_new() and not self.obligations:
			self.load_obligations()
		applicable = [o for o in self.obligations if o.status != "Not Applicable"]
		done = sum(1 if o.status == "Done" else 0.5 if o.status == "Partial" else 0 for o in applicable)
		self.obligations_done_pct = round(done * 100 / len(applicable), 1) if applicable else 0
		if self.risk_class == "Prohibited" and self.status == "In Production":
			frappe.throw(_("A prohibited-class AI system cannot be in production."))

	def classify(self):
		if self.uses_biometric_id or self.social_scoring or self.manipulative:
			return "Prohibited"
		if self.decisions_about_people or self.safety_component:
			return "High"
		if self.interacts_with_people or self.generates_content:
			return "Limited"
		return "Minimal"

	@frappe.whitelist()
	def load_obligations(self, replace=0):
		existing = {(o.reference, o.obligation) for o in self.obligations}
		if int(replace or 0):
			self.set("obligations", [])
			existing = set()
		rows = list(OBLIGATIONS.get(self.override_class or self.classify(), []))
		if self.uses_personal_data:
			rows += PRIVACY
		for ref, text in rows:
			if (ref, text) not in existing:
				self.append("obligations", {"reference": ref, "obligation": text, "status": "Missing"})
