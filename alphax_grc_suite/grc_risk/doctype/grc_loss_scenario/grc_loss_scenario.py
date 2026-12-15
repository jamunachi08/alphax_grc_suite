# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt, now_datetime

from alphax_grc_suite.utils import crq


class GRCLossScenario(Document):
	def validate(self):
		if not self.currency:
			from alphax_grc_suite.utils.scoring import settings

			company = settings().company
			self.currency = (company and frappe.db.get_value("Company", company, "default_currency")) or "SAR"
		if not (flt(self.loss_min) <= flt(self.loss_most_likely) <= flt(self.loss_max)):
			frappe.throw(_("Losses must satisfy minimum ≤ most likely ≤ maximum."))
		if flt(self.contact_frequency) < 0:
			frappe.throw(_("Contact frequency cannot be negative."))
		resistance = self.control_strength
		if self.strength_source == "Linked Risk Controls":
			if not self.risk:
				frappe.throw(_("Link a risk to derive control strength, or switch to Manual."))
			eff = combined_effectiveness(self.risk)
			self.derived_effectiveness = round(eff * 100, 1)
			self.control_strength = crq.strength_label(self.derived_effectiveness)
			resistance = max(0.05, eff)
		self.tef = round(flt(self.contact_frequency) * flt(self.probability_of_action) / 100.0, 4)
		v = crq.vulnerability(self.threat_capability, resistance)
		self.vulnerability = round(v * 100, 2)
		self.lef = round(self.tef * v, 4)
		key = self.name or self.scenario_name
		res = crq.simulate(self.lef, flt(self.loss_min), flt(self.loss_most_likely), flt(self.loss_max), self.iterations, key)
		self.iterations = res["iterations"]
		self.ale_mean, self.ale_p50, self.ale_p90, self.ale_p95 = res["mean"], res["p50"], res["p90"], res["p95"]
		self.annual_probability = res["annual_probability"]
		self.exceedance_json = json.dumps(res["exceedance"])
		self.last_simulated_on = now_datetime()
		self.treated_ale_mean = self.risk_reduction = self.rosi = 0
		if self.treated_strength:
			current = resistance if not isinstance(resistance, str) else crq.LEVEL.get(resistance, 0.5)
			target = crq.LEVEL.get(self.treated_strength, 0.5)
			if target <= current:
				frappe.msgprint(_("Treated control strength ({0}) is not stronger than the current strength ({1}); "
					"the treatment shows no risk reduction.").format(self.treated_strength, self.control_strength),
					indicator="orange", alert=True)
			if target <= current:
				# no stronger control, so the treated loss is the current loss: report zero reduction, not sampling noise
				self.treated_ale_mean = self.ale_mean
				self.risk_reduction = 0
			else:
				tv = crq.vulnerability(self.threat_capability, target)
				# same seed and the same rounding as the untreated run (common random numbers),
				# so the difference reflects the treatment, not noise
				treated = crq.simulate(round(self.tef * tv, 4), flt(self.loss_min), flt(self.loss_most_likely),
					flt(self.loss_max), self.iterations, key)
				self.treated_ale_mean = treated["mean"]
				self.risk_reduction = round(flt(self.ale_mean) - treated["mean"], 2)
			if flt(self.treatment_cost) > 0:
				self.rosi = round((self.risk_reduction - flt(self.treatment_cost)) * 100.0 / flt(self.treatment_cost), 1)

	def on_update(self):
		_roll_up(self.risk)
		before = self.get_doc_before_save()
		if before and before.risk and before.risk != self.risk:
			_roll_up(before.risk)

	def on_trash(self):
		frappe.db.set_value("GRC Loss Scenario", self.name, "risk", None)
		_roll_up(self.risk)


def combined_effectiveness(risk):
	effs = frappe.db.sql("""select c.effectiveness_pct from `tabGRC Risk Control` rc join `tabGRC Control` c on c.name=rc.control
		where rc.parent=%s and rc.parenttype='GRC Risk'""", risk)
	rest = 1.0
	for (e,) in effs:
		rest *= 1 - min(1.0, flt(e) / 100.0)
	return min(0.95, 1 - rest)


def _roll_up(risk):
	if not risk or not frappe.db.exists("GRC Risk", risk):
		return
	total = frappe.db.sql("select ifnull(sum(ale_mean),0) from `tabGRC Loss Scenario` where risk=%s", risk)[0][0]
	frappe.db.set_value("GRC Risk", risk, "annual_loss_expectancy", total, update_modified=False)
