# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from alphax_grc_suite.utils.scoring import level_value


class GRCRiskWorkshop(Document):
	def validate(self):
		for c in self.candidates:
			lv = level_value("GRC Likelihood Level", c.likelihood) if c.likelihood else 0
			iv = level_value("GRC Impact Level", c.impact) if c.impact else 0
			c.score = (lv or 0) * (iv or 0)
			if c.decision == "Merge with Existing" and not c.existing_risk and not c.created_risk:
				frappe.throw(_("Row {0}: choose the existing risk to merge into.").format(c.idx))
		self.risks_created = sum(1 for c in self.candidates if c.created_risk and c.decision == "Create Risk")
		self.risks_merged = sum(1 for c in self.candidates if c.created_risk and c.decision == "Merge with Existing")
		self.candidates_discarded = sum(1 for c in self.candidates if c.decision == "Discard")

	@frappe.whitelist()
	def add_from_library(self, applies_to=None, category=None):
		filters = {"is_active": 1}
		if applies_to:
			filters["applies_to"] = ("in", [applies_to, "All Organisations"])
		if category:
			filters["category"] = category
		have = {c.source_template for c in self.candidates if c.source_template}
		added = 0
		for t in frappe.get_all("GRC Risk Template", filters=filters, fields=["name", "template_name", "category", "cause", "event",
				"consequence", "typical_likelihood", "typical_impact"], order_by="category asc, template_name asc"):
			if t.name in have:
				continue
			self.append("candidates", {"risk_title": t.template_name[:140], "category": t.category, "cause": t.cause, "event": t.event,
				"consequence": t.consequence, "likelihood": t.typical_likelihood, "impact": t.typical_impact, "source_template": t.name,
				"decision": "Pending"})
			added += 1
		self.save()
		return added

	@frappe.whitelist()
	def create_risks(self):
		frappe.has_permission("GRC Risk", "create", throw=True)
		from alphax_grc_suite.grc_risk.doctype.grc_risk_template.grc_risk_template import risk_dict

		created, merged, skipped = [], 0, []
		for c in self.candidates:
			if c.created_risk:
				continue
			if c.decision == "Create Risk":
				if not (c.likelihood and c.impact):
					skipped.append(c.risk_title)
					continue
				d = risk_dict(c.source_template, c.proposed_owner or self.facilitator) if c.source_template else {"doctype": "GRC Risk"}
				d.update({"title": c.risk_title[:140], "category": c.category, "cause": c.cause, "event": c.event or c.risk_title,
					"consequence": c.consequence, "inherent_likelihood": c.likelihood, "inherent_impact": c.impact,
					"risk_owner": c.proposed_owner or self.facilitator, "workshop": self.name, "department": self.department,
					"company": self.company})
				c.created_risk = frappe.get_doc(d).insert().name
				created.append(c.created_risk)
			elif c.decision == "Merge with Existing" and c.existing_risk:
				frappe.get_doc({"doctype": "Comment", "comment_type": "Comment", "reference_doctype": "GRC Risk",
					"reference_name": c.existing_risk, "content": _("Raised again in workshop {0} ({1}): {2}. Workshop score {3}.").format(
						self.name, self.workshop_date, frappe.utils.escape_html(c.risk_title), c.score)}).insert(ignore_permissions=True)
				c.created_risk = c.existing_risk  # marks the row as applied
				merged += 1
		if self.status == "Planned":
			self.status = "Held"
		self.save()
		if created:
			from alphax_grc_suite.utils.ledger import record

			record("Workshop Risks Created", self.doctype, self.name, None, len(created), ", ".join(created))
		return {"created": created, "merged": merged, "skipped": skipped}
