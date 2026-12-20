# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, getdate, nowdate

AUTONOMY = {"Propose only": "Acts with approval", "Act on low-risk steps": "Acts with approval", "Act within limits": "Acts within limits"}


class GRCAIAgentRegister(Document):
	def validate(self):
		before = self.get_doc_before_save()
		if self.last_reviewed and (not before or str(before.last_reviewed or "") != str(self.last_reviewed)):
			self.next_review = add_months(self.last_reviewed, 6)
		elif not self.next_review:
			self.next_review = add_months(nowdate(), 6)
		self.review_overdue = 1 if getdate(self.next_review) < getdate(nowdate()) else 0
		if self.status == "Approved" and self.autonomy == "Acts autonomously" and self.data_classification in ("Secret", "Top Secret"):
			frappe.throw(_("An autonomous agent cannot be approved for Secret or Top Secret data."))


def sync_grc_agent(doc, method=None):
	"""Every AlphaX GRC agent appears in the AI agent register."""
	name = frappe.db.get_value("GRC AI Agent Register", {"grc_agent": doc.name}) or None
	vals = {"source": "AlphaX GRC agent", "grc_agent": doc.name, "platform": "AlphaX GRC Suite", "owner_user": doc.accountable_user,
		"autonomy": AUTONOMY.get(doc.autonomy, "Acts with approval"), "data_classification": "Secret",
		"status": "Approved" if doc.enabled else "Restricted", "risk_rating": "High" if doc.autonomy == "Act within limits" else "Medium",
		"purpose": doc.description or doc.agent_type,
		"tools_and_permissions": _("Job: {0}. Action limit {1} per run.").format(doc.agent_type, doc.max_actions),
		"human_oversight": _("Accountable person {0}; record-creating steps need approval unless autonomy is Act within limits; global pause in GRC Settings.").format(doc.accountable_user)}
	if name:
		reg = frappe.get_doc("GRC AI Agent Register", name)
		reg.update(vals)
	else:
		reg = frappe.get_doc(dict(vals, doctype="GRC AI Agent Register", agent_name=f"AlphaX: {doc.name}"[:140]))
	reg.flags.ignore_permissions = True
	reg.save()


def flag_reviews():
	for name in frappe.get_all("GRC AI Agent Register", filters={"next_review": ["<", nowdate()], "review_overdue": 0}, pluck="name"):
		frappe.db.set_value("GRC AI Agent Register", name, "review_overdue", 1, update_modified=False)
