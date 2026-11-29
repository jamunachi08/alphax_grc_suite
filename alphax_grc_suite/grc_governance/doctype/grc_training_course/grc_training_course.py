# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import add_days, cint, nowdate


class GRCTrainingCourse(Document):
	@frappe.whitelist()
	def assign_to_staff(self, role=None):
		frappe.has_permission("GRC Training Record", "create", throw=True)
		from alphax_grc_suite.utils.acks import _staff

		users = _staff() if not role else set(frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"},
			pluck="parent")) & _staff()
		return assign(self.name, users)


def assign(course, users):
	c = frappe.get_cached_doc("GRC Training Course", course)
	created = 0
	for u in users:
		if frappe.db.exists("GRC Training Record", {"course": course, "user": u, "status": "Assigned"}):
			continue
		valid = frappe.db.exists("GRC Training Record", {"course": course, "user": u, "status": "Completed",
			"valid_until": (">=", nowdate())}) or frappe.db.exists("GRC Training Record", {"course": course, "user": u,
			"status": "Completed", "valid_until": ("is", "not set")})
		if valid:
			continue
		frappe.get_doc({"doctype": "GRC Training Record", "course": course, "user": u, "status": "Assigned",
			"assigned_on": nowdate(), "due_date": add_days(nowdate(), cint(c.due_days) or 30)}).insert(ignore_permissions=True)
		created += 1
	return created
