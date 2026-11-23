# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, getdate

from alphax_grc_suite.utils.ledger import record
from alphax_grc_suite.utils.permissions import is_grc_manager


class GRCException(Document):
	def validate(self):
		if not (self.check or self.finding or self.control):
			frappe.throw(_("Link the exception to a check, finding or control."))
		if self.check and not (self.suppress_values or "").strip():
			frappe.throw(_("List the values to suppress for this check (one per line)."))
		if getdate(self.valid_until) <= getdate():
			frappe.throw(_("Valid Until must be in the future."))
		if getdate(self.valid_until) > add_months(getdate(), 12):
			frappe.throw(_("Exceptions may not exceed 12 months; renew them instead."))
		if self.exception_type == "Compensating Control" and not self.compensating_control:
			frappe.throw(_("Name the compensating control."))

	def before_submit(self):
		if not is_grc_manager():
			frappe.throw(_("Only a GRC Manager can approve an exception."), frappe.PermissionError)
		if frappe.session.user == self.requested_by and frappe.session.user != "Administrator":
			frappe.throw(_("The requester cannot approve their own exception."))
		self.status = "Active"
		self.approved_by = frappe.session.user

	def on_submit(self):
		record("Exception Applied", self.doctype, self.name, None, self.valid_until,
			f"{self.exception_type}: {self.title}", {"check": self.check, "finding": self.finding, "control": self.control})
		if self.finding:
			frappe.get_doc("GRC Finding", self.finding).add_comment("Info", _("Exception {0} approved until {1}.").format(self.name, self.valid_until))

	def on_cancel(self):
		self.db_set("status", "Rejected")


def active_suppressions(check):
	rows = frappe.get_all("GRC Exception", filters={"check": check, "docstatus": 1, "status": "Active",
		"valid_until": (">=", getdate())}, fields=["name", "suppress_values"])
	return [(r.name, [v.strip() for v in (r.suppress_values or "").splitlines() if v.strip()]) for r in rows]
