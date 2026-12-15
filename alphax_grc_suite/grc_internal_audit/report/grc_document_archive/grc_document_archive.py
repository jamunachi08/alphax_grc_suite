# Copyright (c) 2026, Neotec Integrated Solutions
"""Searchable archive of every file attached to a GRC record (evidence, workpapers, reports, policies...)."""
import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = [["File", "attached_to_doctype", "like", "GRC %"], ["File", "is_folder", "=", 0]]
	if f.doctype_name:
		cond.append(["File", "attached_to_doctype", "=", f.doctype_name])
	if f.search:
		cond.append(["File", "file_name", "like", f"%{f.search}%"])
	if f.from_date:
		cond.append(["File", "creation", ">=", f.from_date])
	rows = frappe.get_list("File", filters=cond, fields=["name", "file_name", "file_url", "attached_to_doctype", "attached_to_name",
		"file_size", "is_private", "owner", "creation"], order_by="creation desc", limit_page_length=int(f.limit or 500))
	for r in rows:
		r.size_kb = round((r.file_size or 0) / 1024, 1)
	cols = [
		{"fieldname": "file_name", "label": _("File"), "fieldtype": "Data", "width": 260},
		{"fieldname": "attached_to_doctype", "label": _("Record Type"), "fieldtype": "Data", "width": 170},
		{"fieldname": "attached_to_name", "label": _("Record"), "fieldtype": "Dynamic Link", "options": "attached_to_doctype", "width": 140},
		{"fieldname": "size_kb", "label": _("Size (KB)"), "fieldtype": "Float", "width": 90},
		{"fieldname": "is_private", "label": _("Private"), "fieldtype": "Check", "width": 70},
		{"fieldname": "owner", "label": _("Uploaded By"), "fieldtype": "Link", "options": "User", "width": 160},
		{"fieldname": "creation", "label": _("Uploaded On"), "fieldtype": "Datetime", "width": 150},
		{"fieldname": "file_url", "label": _("Link"), "fieldtype": "Data", "width": 200},
	]
	return cols, rows
