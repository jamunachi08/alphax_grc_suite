# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, getdate, nowdate

from alphax_grc_suite.utils.scoring import OPEN_ACTION, sla_due


class GRCFinding(Document):
	def validate(self):
		if not self.due_date:
			self.due_date = sla_due(self.severity if self.severity != "Observation" else "Low")
		if self.requirement and not self.framework:
			self.framework = frappe.db.get_value("GRC Requirement", self.requirement, "framework")
		if self.status == "Closed":
			open_actions = frappe.db.count("GRC Action", {"reference_doctype": self.doctype,
				"reference_name": self.name, "status": ("in", OPEN_ACTION)}) if not self.is_new() else 0
			if open_actions:
				frappe.throw(_("Close or cancel the {0} open action(s) before closing this finding.").format(open_actions))
			if not self.closed_on:
				self.closed_on = nowdate()
		else:
			self.closed_on = None
		if self.status == "Risk Accepted" and not self.risk:
			frappe.throw(_("Link the risk (with an approved acceptance) when a finding is risk-accepted."))
		self.is_overdue = int(self.status not in ("Closed", "Risk Accepted") and getdate(self.due_date) < getdate())
		from alphax_grc_suite.utils.priority import score_finding

		self.priority_score, self.priority_band, self.priority_basis = score_finding(self)
		before = self.get_doc_before_save()
		if self.status == "Closed" and before and before.status != "Closed" and self.severity in ("Critical", "High"):
			from alphax_grc_suite.utils.scoring import settings

			roles = set(frappe.get_roles())
			if cint(settings().finding_close_requires_manager) and not roles & {"System Manager", "GRC Manager", "Internal Auditor"}:
				frappe.throw(_("High and Critical findings are closed by a GRC Manager or Internal Auditor after validation."))
			if frappe.session.user == self.finding_owner and frappe.session.user != "Administrator":
				frappe.throw(_("The finding owner cannot close their own High/Critical finding."))

	def after_insert(self):
		from alphax_grc_suite.utils.ledger import record

		record("Finding Opened", self.doctype, self.name, None, f"{self.severity} / {self.priority_band}", self.title,
			{"source": self.source_type, "source_name": self.source_name})

	def on_change(self):
		before = self.get_doc_before_save()
		if not before:
			return
		from alphax_grc_suite.utils.ledger import record

		closed = ("Closed", "Risk Accepted")
		if self.status in closed and before.status not in closed:
			record("Finding Resolved", self.doctype, self.name, before.status, self.status, self.title)
		elif before.status in closed and self.status not in closed:
			record("Finding Reopened", self.doctype, self.name, before.status, self.status, self.title)
		if before.priority_band and before.priority_band != self.priority_band:
			record("Priority Changed", self.doctype, self.name, f"{before.priority_band} ({before.priority_score})",
				f"{self.priority_band} ({self.priority_score})", self.title)

	@frappe.whitelist()
	def create_action(self, title, action_owner, due_date=None, description=None):
		action = frappe.get_doc({
			"doctype": "GRC Action",
			"title": title,
			"reference_doctype": self.doctype,
			"reference_name": self.name,
			"action_type": "Corrective",
			"priority": self.severity if self.severity != "Observation" else "Low",
			"action_owner": action_owner,
			"due_date": due_date or self.due_date,
			"description": description,
		}).insert()
		if self.status == "Open":
			self.db_set("status", "Action Planned")
		return action.name
