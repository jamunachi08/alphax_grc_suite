# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, cint, getdate, nowdate

from alphax_grc_suite.utils.scoring import (
	OPEN_ACTION,
	compute_residual,
	level_name,
	level_value,
	rating_for,
	settings,
)

L_DT, I_DT = "GRC Likelihood Level", "GRC Impact Level"
APPETITE_LEVELS = {"Zero": 2, "Low": 6, "Moderate": 12, "High": 16}


def appetite_for(category):
	"""Category threshold if configured, otherwise the global appetite from GRC Settings."""
	if category:
		max_score, level = frappe.db.get_value("GRC Risk Category", category, ["max_residual_score", "appetite_level"]) or (0, None)
		if cint(max_score):
			return cint(max_score)
		if level in APPETITE_LEVELS:
			return APPETITE_LEVELS[level]
	return cint(settings().risk_appetite_score)


class GRCRisk(Document):
	def validate(self):
		self._dedupe_children()
		self._score()
		self._review_dates()
		if self.treatment == "Accept" and not self.is_new() and not self.acceptance:
			if self.residual_rating in ("High", "Critical"):
				frappe.msgprint(
					_("High residual risk marked as Accept: raise a GRC Risk Acceptance for formal approval."),
					indicator="orange",
					alert=True,
				)

	def _dedupe_children(self):
		for table, key in (("assets", "asset"), ("threats", "threat"), ("controls", "control")):
			seen, keep = set(), []
			for row in self.get(table):
				if row.get(key) and row.get(key) not in seen:
					seen.add(row.get(key))
					keep.append(row)
			self.set(table, keep)

	def _score(self):
		il, ii = level_value(L_DT, self.inherent_likelihood), level_value(I_DT, self.inherent_impact)
		self.inherent_score = il * ii
		self.inherent_rating = rating_for(self.inherent_score) if self.inherent_score else None

		pairs = []
		for row in self.controls:
			ctype, eff = frappe.db.get_value("GRC Control", row.control, ["control_type", "effectiveness_pct"]) or (None, 0)
			row.control_type, row.effectiveness_pct = ctype, eff
			pairs.append((ctype, eff))

		if il and ii:
			rl, ri, p, r = compute_residual(il, ii, pairs)
			self.preventive_effectiveness, self.responsive_effectiveness = p, r
			if not self.override_residual:
				self.residual_likelihood = level_name(L_DT, rl)
				self.residual_impact = level_name(I_DT, ri)

		rl = level_value(L_DT, self.residual_likelihood) or il
		ri = level_value(I_DT, self.residual_impact) or ii
		if self.override_residual and (rl > il or ri > ii):
			frappe.throw(_("Residual likelihood/impact cannot exceed inherent values."))
		self.residual_score = rl * ri
		self.residual_rating = rating_for(self.residual_score) if self.residual_score else None
		self.appetite_threshold = appetite_for(self.category)
		self.within_appetite = 1 if self.residual_score and self.residual_score <= self.appetite_threshold else 0
		if self.inherent_score and self.status == "Identified":
			self.status = "Assessed"

	def _review_dates(self):
		if not self.next_review_date:
			base = getdate(self.last_reviewed_on or nowdate())
			self.next_review_date = add_months(base, cint(settings().default_review_months) or 6)

	def on_update(self):
		self.db_set(
			"open_actions",
			frappe.db.count("GRC Action", {"reference_doctype": self.doctype, "reference_name": self.name,
				"status": ("in", OPEN_ACTION)}),
			update_modified=False,
		)

	def on_change(self):
		before = self.get_doc_before_save()
		if before and before.residual_rating != self.residual_rating and self.residual_rating:
			from alphax_grc_suite.utils.ledger import record

			record("Risk Rating Changed", self.doctype, self.name, f"{before.residual_rating} ({before.residual_score})",
				f"{self.residual_rating} ({self.residual_score})", self.title)

	@frappe.whitelist()
	def mark_reviewed(self):
		self.last_reviewed_on = nowdate()
		self.next_review_date = add_months(getdate(), cint(settings().default_review_months) or 6)
		self.save()
		return self.next_review_date

	@frappe.whitelist()
	def suggest_controls(self):
		"""Controls not yet linked whose mapped requirements are shared with linked controls,
		ranked by how many threats/assets of this risk they are already used against elsewhere."""
		linked = {r.control for r in self.controls}
		threats = [r.threat for r in self.threats]
		if not threats:
			return []
		peers = frappe.get_all("GRC Risk Threat", filters={"threat": ("in", threats), "parent": ("!=", self.name)},
			pluck="parent", distinct=True)
		if not peers:
			return []
		rows = frappe.db.sql(
			"""select rc.control, count(*) uses, c.title, c.control_type, c.effectiveness_pct
			from `tabGRC Risk Control` rc join `tabGRC Control` c on c.name = rc.control
			where rc.parent in %(peers)s and rc.parenttype='GRC Risk'
			group by rc.control, c.title, c.control_type, c.effectiveness_pct
			order by uses desc limit 15""",
			{"peers": peers},
			as_dict=True,
		)
		return [r for r in rows if r.control not in linked]
