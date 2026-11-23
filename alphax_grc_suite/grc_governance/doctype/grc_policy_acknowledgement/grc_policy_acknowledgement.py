# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime


class GRCPolicyAcknowledgement(Document):
	def validate(self):
		if self.status == "Acknowledged" and not self.acknowledged_on:
			if frappe.session.user not in (self.user, "Administrator") and not frappe.has_permission(
				"GRC Policy", "write"
			):
				frappe.throw(_("Only {0} can acknowledge this policy.").format(self.user))
			self.acknowledged_on = now_datetime()
			self.ip_address = getattr(frappe.local, "request_ip", None)

	def on_update(self):
		_update_counts(self.policy)


def _update_counts(policy):
	total = frappe.db.count("GRC Policy Acknowledgement", {"policy": policy})
	done = frappe.db.count("GRC Policy Acknowledgement", {"policy": policy, "status": "Acknowledged"})
	frappe.db.set_value("GRC Policy", policy, {"ack_total": total, "ack_done": done}, update_modified=False)


def has_permission(doc, ptype="read", user=None):
	user = user or frappe.session.user
	if doc.user == user:
		return True
	roles = set(frappe.get_roles(user))
	return bool(roles & {"System Manager", "GRC Manager", "GRC Analyst", "GRC Viewer"})


def get_permission_query_conditions(user=None):
	user = user or frappe.session.user
	roles = set(frappe.get_roles(user))
	if roles & {"System Manager", "GRC Manager", "GRC Analyst", "GRC Viewer"}:
		return ""
	return "`tabGRC Policy Acknowledgement`.user = {0}".format(frappe.db.escape(user))
