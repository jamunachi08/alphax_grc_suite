# Copyright (c) 2026, Neotec Integrated Solutions
"""ESG report for a year: every active metric, prior-year comparison, target tracking, evidence, verification by
someone other than the data owner, and maker-checker approval before publishing."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt, now_datetime


class GRCESGReport(Document):
	def before_insert(self):
		if not self.values:
			for m in frappe.get_all("GRC ESG Metric", filters={"active": 1}, fields=["name", "metric_owner"], order_by="pillar asc, name asc"):
				self.append("values", {"metric": m.name, "data_owner": m.metric_owner, "status": "Pending"})
		if not self.prepared_by:
			self.prepared_by = frappe.session.user

	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status != self.status and not self.flags.status_ok:
			frappe.throw(_("Use the report actions to change the status."))
		if before and before.status in ("Approved", "Published") and not self.flags.status_ok:
			frappe.throw(_("An approved ESG report is locked."))
		prior = self._prior_values()
		filled = 0
		for v in self.values:
			m = frappe.db.get_value("GRC ESG Metric", v.metric, ["direction", "target", "unit"], as_dict=True) or {}
			has = v.value not in (None, "") and (flt(v.value) != 0 or v.status != "Pending") or bool(v.text_value)
			filled += 1 if has else 0
			v.prior_value = prior.get(v.metric)
			v.change_percent = round((flt(v.value) - flt(v.prior_value)) * 100 / abs(flt(v.prior_value)), 1) if v.prior_value else 0
			tgt = m.get("target")
			v.on_track = 1 if tgt not in (None, 0) and has and ((m.get("direction") == "Lower is Better" and flt(v.value) <= tgt) or
				(m.get("direction") == "Higher is Better" and flt(v.value) >= tgt)) else 0
			if v.status == "Verified" and not v.verified_by:
				frappe.throw(_("Row {0}: use Verify Values to mark data as verified.").format(v.idx))
		self.completeness = round(filled * 100 / len(self.values), 1) if self.values else 0

	def _prior_values(self):
		prev = frappe.get_all("GRC ESG Report", filters={"reporting_year": cint(self.reporting_year) - 1, "company": self.company,
			"status": ["in", ["Approved", "Published"]]}, pluck="name", limit=1)
		if not prev:
			return {}
		return {r.metric: r.value for r in frappe.get_all("GRC ESG Value", filters={"parent": prev[0]}, fields=["metric", "value"])}

	def _status(self, s):
		self.status = s
		self.flags.status_ok = True
		self.save()
		self.flags.status_ok = False

	@frappe.whitelist()
	def verify_values(self):
		n = 0
		for v in self.values:
			if v.status == "Submitted" and v.data_owner != frappe.session.user:
				v.status, v.verified_by = "Verified", frappe.session.user
				n += 1
		self.save()
		return n

	@frappe.whitelist()
	def submit_for_review(self):
		pending = [v.metric for v in self.values if v.status == "Pending"]
		if pending:
			frappe.throw(_("{0} metrics are still pending: {1}").format(len(pending), ", ".join(pending[:10])))
		self._status("In Review")
		return self.status

	@frappe.whitelist()
	def approve(self):
		frappe.only_for(("GRC Manager", "System Manager"))
		if self.status != "In Review":
			frappe.throw(_("Only a report in review can be approved."))
		if frappe.session.user == self.prepared_by:
			frappe.throw(_("The preparer cannot approve their own report."))
		unverified = [v.metric for v in self.values if v.status != "Verified"]
		if unverified:
			frappe.throw(_("Verify every value before approval ({0} left).").format(len(unverified)))
		self.approved_by, self.approved_on = frappe.session.user, now_datetime()
		self._status("Approved")
		self._write_readings()
		return self.status

	def _write_readings(self):
		"""Approved values become the metric's reading for the year, so the ESG tracker and the report agree."""
		period = str(self.reporting_year)
		for v in self.values:
			if v.value in (None, "") and not v.text_value:
				continue
			m = frappe.get_doc("GRC ESG Metric", v.metric)
			row = next((r for r in m.readings if r.period == period), None) or m.append("readings", {"period": period})
			row.value, row.verified, row.note = v.value, 1, _("From ESG report {0}").format(self.name)
			m.flags.ignore_permissions = True
			m.save()

	@frappe.whitelist()
	def publish(self):
		frappe.only_for(("GRC Manager", "System Manager"))
		if self.status != "Approved":
			frappe.throw(_("Approve the report first."))
		self._status("Published")
		return self.status
