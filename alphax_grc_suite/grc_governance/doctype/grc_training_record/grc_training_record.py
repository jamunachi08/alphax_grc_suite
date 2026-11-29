# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, cint, flt, getdate, nowdate


class GRCTrainingRecord(Document):
	def validate(self):
		course = frappe.get_cached_doc("GRC Training Course", self.course)
		if self.score not in (None, "") and self.status in ("Assigned",) and self.completed_on:
			self.status = "Completed" if flt(self.score) >= flt(course.passing_score) else "Failed"
		if self.status == "Completed":
			if course.passing_score and self.score not in (None, "") and flt(self.score) < flt(course.passing_score):
				frappe.throw(_("Score {0}% is below the passing score {1}%.").format(self.score, course.passing_score))
			self.completed_on = self.completed_on or nowdate()
			self.valid_until = add_months(getdate(self.completed_on), cint(course.renew_months)) if cint(course.renew_months) else None
		self.is_overdue = int(self.status == "Assigned" and bool(self.due_date) and getdate(self.due_date) < getdate())


def daily():
	from alphax_grc_suite.grc_governance.doctype.grc_training_course.grc_training_course import assign

	frappe.db.sql("""update `tabGRC Training Record` set is_overdue = if(status='Assigned' and due_date < %s, 1, 0)""", nowdate())
	for r in frappe.get_all("GRC Training Record", filters={"status": "Completed", "valid_until": ("<", nowdate())},
			fields=["course", "user"]):
		assign(r.course, [r.user])
	frappe.db.commit()


MANAGERS = {"System Manager", "GRC Manager", "GRC Analyst", "GRC Viewer", "Internal Auditor"}


def has_permission(doc, ptype="read", user=None):
	user = user or frappe.session.user
	if set(frappe.get_roles(user)) & MANAGERS:
		return True
	return doc.user == user and ptype == "read"


def get_permission_query_conditions(user=None):
	user = user or frappe.session.user
	if set(frappe.get_roles(user)) & MANAGERS:
		return ""
	return "`tabGRC Training Record`.user = {0}".format(frappe.db.escape(user))
