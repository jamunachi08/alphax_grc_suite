import frappe
from frappe import _
from frappe.utils import date_diff, getdate

SOURCES = [
	("GRC Action", "title", "action_owner", ("Open", "In Progress", "Pending Verification"), "priority"),
	("GRC Finding", "title", "finding_owner", ("Open", "Action Planned", "In Remediation", "Pending Validation"), "severity"),
	("GRC Evidence Request", "title", "assigned_to", ("Open",), None),
	("GRC Vulnerability", "title", None, ("Open", "In Remediation"), "severity"),
	("GRC Data Subject Request", "requester_name", "assigned_to", ("Received", "Verifying Identity", "In Progress", "Extended"), None),
]


def execute(filters=None):
	f = frappe._dict(filters or {})
	today = getdate()
	rows = []
	for dt, title, owner, states, sev in SOURCES:
		fields = ["name", f"{title} as title", "due_date", "status"] + ([f"{owner} as owner"] if owner else []) + ([f"{sev} as severity"] if sev else [])
		cond = {"status": ("in", states), "due_date": ("<", today)}
		if f.owner and owner:
			cond[owner] = f.owner
		for r in frappe.get_list(dt, filters=cond, fields=fields, limit_page_length=0):
			r.update({"doctype_name": dt, "days_overdue": date_diff(today, r.due_date)})
			rows.append(r)
	rows.sort(key=lambda r: -r["days_overdue"])
	cols = [
		{"fieldname": "doctype_name", "label": _("Type"), "fieldtype": "Data", "width": 160},
		{"fieldname": "name", "label": _("Document"), "fieldtype": "Dynamic Link", "options": "doctype_name", "width": 130},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 280},
		{"fieldname": "owner", "label": _("Owner"), "fieldtype": "Link", "options": "User", "width": 150},
		{"fieldname": "severity", "label": _("Severity"), "fieldtype": "Data", "width": 90},
		{"fieldname": "status", "label": _("Status"), "fieldtype": "Data", "width": 120},
		{"fieldname": "due_date", "label": _("Due"), "fieldtype": "Date", "width": 100},
		{"fieldname": "days_overdue", "label": _("Days Overdue"), "fieldtype": "Int", "width": 100},
	]
	return cols, rows
