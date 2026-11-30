# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, get_url_to_form, getdate, nowdate

IMPACT = {"Low": 1, "Medium": 2, "High": 3, "Severe": 4}
VELOCITY = {"Slow": 1, "Moderate": 2, "Fast": 3}
PROXIMITY = {"18+ months": 1, "6-18 months": 2, "0-6 months": 3}
TREND = {"Falling": 0.8, "Stable": 1.0, "Rising": 1.25}
PREPARED = {"Prepared": 0.7, "Partly Prepared": 0.9, "Not Prepared": 1.0}
REVIEW_MONTHS = {"0-6 months": 1, "6-18 months": 3, "18+ months": 6}


def watch_score(doc):
	"""Impact (1-4) x velocity (1-3) x proximity (1-3), scaled to 100, adjusted for trend and preparedness."""
	base = IMPACT.get(doc.potential_impact, 2) * VELOCITY.get(doc.velocity, 2) * PROXIMITY.get(doc.horizon, 2)
	return max(1, min(100, round(base / 36 * 100 * TREND.get(doc.trend, 1) * PREPARED.get(doc.preparedness, 1))))


class GRCEmergingRisk(Document):
	def validate(self):
		self.watch_score = watch_score(self)
		if not self.next_review and self.status == "Watching":
			self.next_review = add_months(getdate(self.identified_on or nowdate()), REVIEW_MONTHS.get(self.horizon, 3))
		if self.status == "Escalated" and not self.escalated_risk:
			frappe.throw(_("Use Escalate to Risk Register so the register entry is created and linked."))

	@frappe.whitelist()
	def escalate(self, risk_owner=None, likelihood=None, impact=None):
		frappe.has_permission("GRC Risk", "create", throw=True)
		if self.escalated_risk:
			return self.escalated_risk
		lk = likelihood or frappe.db.get_value("GRC Likelihood Level", {"level": {"0-6 months": 3, "6-18 months": 2}.get(self.horizon, 2)})
		im = impact or frappe.db.get_value("GRC Impact Level", {"level": {"Low": 2, "Medium": 3, "High": 4, "Severe": 5}[self.potential_impact or "Medium"]})
		risk = frappe.get_doc({
			"doctype": "GRC Risk", "title": self.title[:140], "title_ar": self.title_ar, "category": self.category,
			"risk_owner": risk_owner or self.watch_owner, "event": self.title, "cause": self.signal,
			"inherent_likelihood": lk, "inherent_impact": im, "emerging_risk": self.name,
			"treatment_notes": _("Escalated from emerging risk {0} ({1}, {2}).").format(self.name, self.source, self.horizon),
		}).insert()
		self.escalated_risk, self.status = risk.name, "Escalated"
		self.save()
		from alphax_grc_suite.utils.ledger import record

		record("Emerging Risk Escalated", self.doctype, self.name, "Watching", risk.name, self.title)
		return risk.name

	@frappe.whitelist()
	def mark_reviewed(self):
		self.next_review = add_months(getdate(), REVIEW_MONTHS.get(self.horizon, 3))
		self.save()
		return self.next_review


def daily():
	"""Remind owners of emerging risks due for review (weekly, on Sundays)."""
	if getdate().weekday() != 6:
		return []
	from alphax_grc_suite.tasks import _notify

	due = frappe.get_all("GRC Emerging Risk", filters={"status": "Watching", "next_review": ("<=", nowdate())},
		fields=["name", "title", "watch_owner", "watch_score"])
	by = {}
	for d in due:
		by.setdefault(d.watch_owner, []).append(d)
	for owner, rows in by.items():
		_notify([owner], _("{0} emerging risks are due for review").format(len(rows)),
			"<br>".join(f"<a href='{get_url_to_form('GRC Emerging Risk', r.name)}'>{r.title}</a> · {r.watch_score}" for r in rows))
	return due
