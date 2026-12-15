# Copyright (c) 2026, Neotec Integrated Solutions
import frappe


def daily():
	from alphax_grc_suite.internal_audit import committee, universe

	for fn in (universe.refresh_all, committee.refresh_oversight, _remind_procedures):
		try:
			fn()
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"Internal audit daily task {fn.__name__} failed")


def _remind_procedures():
	from frappe.utils import add_days, nowdate

	for p in frappe.get_all("GRC Audit Procedure", filters={"status": ["in", ["Not Started", "In Progress"]], "due_date": add_days(nowdate(), 2),
		"assigned_to": ["is", "set"]}, fields=["name", "title", "assigned_to", "engagement"]):
		frappe.get_doc({"doctype": "Notification Log", "for_user": p.assigned_to, "type": "Alert", "document_type": "GRC Audit Procedure",
			"document_name": p.name, "subject": f"Audit procedure due in 2 days: {p.title} ({p.engagement})"}).insert(ignore_permissions=True)
