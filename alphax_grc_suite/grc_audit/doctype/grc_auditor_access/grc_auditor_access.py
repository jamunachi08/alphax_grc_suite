# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, getdate


class GRCAuditorAccess(Document):
	def validate(self):
		if getdate(self.expires_on) > add_months(getdate(), 6):
			frappe.throw(_("Auditor access may not exceed 6 months; extend it when needed."))
		if not frappe.db.exists("Has Role", {"parent": self.auditor, "role": "GRC External Auditor"}):
			user = frappe.get_doc("User", self.auditor)
			user.append("roles", {"role": "GRC External Auditor"})
			user.flags.ignore_permissions = True
			user.save()
