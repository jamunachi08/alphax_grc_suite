# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, flt, nowdate

from alphax_grc_suite.utils.permissions import is_grc_manager


class GRCBusinessImpactAnalysis(Document):
	def validate(self):
		if flt(self.rto_hours) <= 0 or flt(self.mtpd_hours) <= 0:
			frappe.throw(_("RTO and MTPD must be greater than zero."))
		if flt(self.rto_hours) > flt(self.mtpd_hours):
			frappe.throw(_("RTO ({0} h) cannot exceed the maximum tolerable period of disruption ({1} h).").format(
				self.rto_hours, self.mtpd_hours))
		if flt(self.rpo_hours) < 0:
			frappe.throw(_("RPO cannot be negative."))
		self.criticality = self._criticality()
		gaps = 0
		seen = set()
		for d in self.dependencies:
			if d.asset in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(d.idx, d.asset))
			seen.add(d.asset)
			rto, rpo = frappe.db.get_value("GRC Asset", d.asset, ["rto_hours", "rpo_hours"]) or (None, None)
			d.asset_rto, d.asset_rpo = rto, rpo
			notes = []
			if not flt(rto):
				notes.append("no RTO defined")
			elif flt(rto) > flt(self.rto_hours):
				notes.append(f"RTO {flt(rto):g}h > {flt(self.rto_hours):g}h")
			if rpo is None or (flt(rpo) == 0 and not flt(rto)):
				pass
			elif flt(rpo) > flt(self.rpo_hours):
				notes.append(f"RPO {flt(rpo):g}h > {flt(self.rpo_hours):g}h")
			d.gap = 1 if notes else 0
			d.gap_note = "; ".join(notes)[:140] or None
			gaps += d.gap
		self.gap_count = gaps
		if self.status == "Approved" and self.has_value_changed("status"):
			if not is_grc_manager() and frappe.session.user != self.process_owner:
				frappe.throw(_("The process owner or a GRC Manager approves the BIA."))
			self.approved_by = frappe.session.user
			if not self.next_review:
				self.next_review = add_months(nowdate(), 12)

	def _criticality(self):
		rto = flt(self.rto_hours)
		by_rto = 4 if rto <= 4 else 3 if rto <= 24 else 2 if rto <= 72 else 1
		levels = [frappe.db.get_value("GRC Impact Level", x, "level") or 0
			for x in (self.impact_4h, self.impact_24h) if x]
		by_impact = 4 if any(l >= 5 for l in levels) else 3 if any(l >= 4 for l in levels) else 0
		return {4: "Critical", 3: "High", 2: "Medium", 1: "Low"}[max(by_rto, by_impact)]

	@frappe.whitelist()
	def raise_gap_findings(self):
		created = 0
		for d in self.dependencies:
			if not d.gap or frappe.db.exists("GRC Finding", {"source_name": self.name, "title": ("like", f"%{d.asset}%")}):
				continue
			frappe.get_doc({
				"doctype": "GRC Finding", "title": _("Recovery gap: {0} for {1}").format(d.asset, self.process_name)[:140],
				"severity": "High" if self.criticality in ("Critical", "High") else "Medium", "source_type": "Self-Identified",
				"source_doctype": self.doctype, "source_name": self.name, "control": "AXC-BCM-02" if frappe.db.exists("GRC Control", "AXC-BCM-02") else None,
				"condition": _("{0}: {1}. The process needs RTO {2} h / RPO {3} h.").format(d.asset, d.gap_note, self.rto_hours, self.rpo_hours),
				"finding_owner": self.process_owner,
			}).insert(ignore_permissions=True)
			created += 1
		return created
