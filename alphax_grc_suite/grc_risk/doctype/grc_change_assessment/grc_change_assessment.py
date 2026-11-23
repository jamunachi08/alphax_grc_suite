# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, nowdate

from alphax_grc_suite.utils.permissions import is_grc_manager

SIGNIFICANT = ("new_external_interface", "auth_change", "new_data_type", "hosting_change", "architecture_change",
	"security_tool_change")
ADAPTIVE = ("new_third_party", "crypto_change")
TOPIC_CONTROLS = {
	"new_external_interface": ["AXC-NET-01", "AXC-OPS-04", "AXC-DAT-03"],
	"auth_change": ["AXC-IAM-01", "AXC-IAM-02", "AXC-IAM-03"],
	"new_data_type": ["AXC-AST-02", "AXC-PRV-01", "AXC-DAT-02"],
	"hosting_change": ["AXC-TPR-02", "AXC-AST-02", "AXC-BCM-01"],
	"new_third_party": ["AXC-TPR-01"],
	"crypto_change": ["AXC-DAT-01"],
	"architecture_change": ["AXC-RSK-03", "AXC-BCM-01", "AXC-NET-01"],
	"security_tool_change": ["AXC-OPS-01", "AXC-OPS-05", "AXC-OPS-06"],
}


class GRCChangeAssessment(Document):
	def validate(self):
		flags = [f for f in SIGNIFICANT + ADAPTIVE if self.get(f)]
		self.significance = ("Significant" if any(self.get(f) for f in SIGNIFICANT)
			else "Adaptive" if any(self.get(f) for f in ADAPTIVE) else "Routine")
		assets = [r.asset for r in self.assets]
		risks = frappe.get_all("GRC Risk Asset", filters={"asset": ("in", assets or [""]), "parenttype": "GRC Risk"},
			pluck="parent", distinct=True)
		risk_controls = frappe.get_all("GRC Risk Control", filters={"parent": ("in", risks or [""]), "parenttype": "GRC Risk"},
			pluck="control", distinct=True)
		controls = set(risk_controls)
		for f in flags:
			controls.update(c for c in TOPIC_CONTROLS[f] if frappe.db.exists("GRC Control", c))
		self.impacted_controls = ", ".join(sorted(controls))
		self.impacted_risks = ", ".join(sorted(set(risks)))
		personal = any(frappe.db.get_value("GRC Asset", a, "contains_personal_data") for a in assets)
		self.privacy_review_needed = int(bool(self.new_data_type or (personal and (self.hosting_change or self.new_third_party))))
		if self.status == "Draft" and flags:
			self.status = "Assessed"
		if self.status == "Approved" and self.has_value_changed("status"):
			if self.significance == "Significant" and not is_grc_manager():
				frappe.throw(_("Significant changes must be approved by a GRC Manager."))
			self.approved_by = frappe.session.user
		if self.status == "Verified" and not (self.verification_notes or "").strip():
			frappe.throw(_("Record the post-implementation verification."))

	@frappe.whitelist()
	def create_reassessment_actions(self):
		created = 0
		for code in [c.strip() for c in (self.impacted_controls or "").split(",") if c.strip()]:
			if frappe.db.exists("GRC Action", {"reference_doctype": self.doctype, "reference_name": self.name,
					"title": ("like", f"%{code}%")}):
				continue
			owner = frappe.db.get_value("GRC Control", code, "control_owner") or self.requested_by or frappe.session.user
			frappe.get_doc({
				"doctype": "GRC Action", "title": _("Reassess {0} after change {1}").format(code, self.name)[:140],
				"reference_doctype": self.doctype, "reference_name": self.name, "action_type": "Preventive",
				"priority": "High" if self.significance == "Significant" else "Medium",
				"action_owner": owner, "due_date": add_days(self.planned_date or nowdate(), 14),
				"description": self.title,
			}).insert(ignore_permissions=True)
			created += 1
		return created
