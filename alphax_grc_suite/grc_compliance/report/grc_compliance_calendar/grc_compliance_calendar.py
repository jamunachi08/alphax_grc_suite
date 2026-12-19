import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, getdate

SOURCES = [
	("GRC Recurring Obligation", "title", "next_due", "obligation_owner", {"active": 1}, "Obligation"),
	("GRC Control", "title", "next_test_due", "control_owner", {"status": ("!=", "Retired")}, "Control test"),
	("GRC Policy", "title", "next_review_date", "policy_owner", {"status": "Published"}, "Policy review"),
	("GRC Risk", "title", "next_review_date", "risk_owner", {"status": ("!=", "Closed")}, "Risk review"),
	("GRC Evidence", "title", "valid_until", "collected_by", {"status": ("!=", "Rejected")}, "Evidence expiry"),
	("GRC Third Party", "party_name", "next_assessment_due", "relationship_owner", {"status": ("!=", "Offboarded")}, "Vendor reassessment"),
	("GRC Third Party", "party_name", "contract_end", "relationship_owner", {"status": ("!=", "Offboarded")}, "Contract end"),
	("GRC Risk Acceptance", "risk_title", "valid_until", "requested_by", {"docstatus": 1, "status": "Approved"}, "Acceptance expiry"),
	("GRC Exception", "title", "valid_until", "requested_by", {"docstatus": 1, "status": "Active"}, "Exception expiry"),
	("GRC Audit Engagement", "title", "start_date", "lead_auditor", {"status": ("!=", "Closed")}, "Audit fieldwork"),
	("GRC Compliance Requirement", "title", "due_date", "requirement_owner", {"stage": ("not in", ("Closed", "Closed - Not Applicable"))}, "Regulatory requirement"),
	("GRC Regulatory Submission", "title", "due_date", "owner_user", {"status": "Planned"}, "Regulator submission"),
	("GRC Compliance Monitoring Run", "requirement_title", "due_on", "performed_by", {"status": ("in", ("Scheduled", "Overdue"))}, "Compliance monitoring"),
	("GRC Data Subject Request", "requester_name", "due_date", "assigned_to", {"status": ("not in", ("Completed", "Rejected"))}, "DSR deadline"),
]


def collect(days=90, include_overdue=1):
	today = getdate()
	end = add_days(today, cint(days))
	rows = []
	for dt, title, date_field, owner, cond, kind in SOURCES:
		f = dict(cond)
		f[date_field] = ("between", [add_days(today, -365) if include_overdue else today, end])
		for r in frappe.get_list(dt, filters=f, fields=["name", f"{title} as title", f"{date_field} as due", f"{owner} as owner"],
				limit_page_length=0):
			rows.append({"kind": kind, "doctype_name": dt, "name": r.name, "title": r.title, "due": r.due,
				"owner": r.owner, "days": date_diff(r.due, today)})
	rows.sort(key=lambda r: (r["due"], r["kind"]))
	return rows


def execute(filters=None):
	f = frappe._dict(filters or {})
	rows = collect(cint(f.days) or 90, cint(f.include_overdue if f.include_overdue is not None else 1))
	if f.owner:
		rows = [r for r in rows if r["owner"] == f.owner]
	cols = [
		{"fieldname": "due", "label": _("Due"), "fieldtype": "Date", "width": 100},
		{"fieldname": "days", "label": _("Days"), "fieldtype": "Int", "width": 70},
		{"fieldname": "kind", "label": _("What"), "fieldtype": "Data", "width": 150},
		{"fieldname": "doctype_name", "label": _("Type"), "fieldtype": "Data", "hidden": 1},
		{"fieldname": "name", "label": _("Document"), "fieldtype": "Dynamic Link", "options": "doctype_name", "width": 140},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 320},
		{"fieldname": "owner", "label": _("Owner"), "fieldtype": "Link", "options": "User", "width": 160},
	]
	overdue = sum(1 for r in rows if r["days"] < 0)
	summary = [{"label": _("Items"), "value": len(rows), "indicator": "blue"},
		{"label": _("Overdue"), "value": overdue, "indicator": "red"},
		{"label": _("Due in 30 days"), "value": sum(1 for r in rows if 0 <= r["days"] <= 30), "indicator": "orange"}]
	return cols, rows, None, None, summary
