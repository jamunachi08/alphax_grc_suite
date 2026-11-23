# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from alphax_grc_suite.utils.scoring import control_effectiveness


class GRCControl(Document):
	def validate(self):
		self.control_code = (self.control_code or "").strip()
		self.effectiveness_pct = control_effectiveness(
			self.design_effectiveness, self.operating_effectiveness, self.status
		)
		seen = set()
		for row in self.mappings:
			fw = frappe.db.get_value("GRC Requirement", row.requirement, "framework")
			if fw and row.framework != fw:
				row.framework = fw
			if row.requirement in seen:
				frappe.throw(_("Row {0}: requirement {1} is mapped twice.").format(row.idx, row.requirement))
			seen.add(row.requirement)
		self.mapped_frameworks = ", ".join(sorted({r.framework for r in self.mappings if r.framework}))
		from alphax_grc_suite.utils.narrative import score

		self.narrative_score, gaps = score(self.implementation_narrative, self.control_owner)
		self.narrative_gaps = "\n".join(f"- {g}" for g in gaps) or None
		if self.responsibility != "Internal" and not self.inherited_from:
			frappe.throw(_("Select the third party this control is inherited from or shared with."))

	def on_change(self):
		before = self.get_doc_before_save()
		if before and before.effectiveness_pct != self.effectiveness_pct:
			from alphax_grc_suite.utils.ledger import record

			record("Control Effectiveness Changed", self.doctype, self.name, before.effectiveness_pct,
				self.effectiveness_pct, self.title)
