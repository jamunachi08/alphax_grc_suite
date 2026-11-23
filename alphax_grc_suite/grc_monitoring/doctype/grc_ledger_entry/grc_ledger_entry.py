# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document


class GRCLedgerEntry(Document):
	def before_insert(self):
		if not self.flags.ledger_write:
			frappe.throw(_("Ledger entries are written by the system only."), frappe.PermissionError)

	def validate(self):
		if not self.is_new():
			frappe.throw(_("Ledger entries cannot be changed."), frappe.PermissionError)

	def on_trash(self):
		if not frappe.flags.in_uninstall:
			frappe.throw(_("Ledger entries cannot be deleted."), frappe.PermissionError)
