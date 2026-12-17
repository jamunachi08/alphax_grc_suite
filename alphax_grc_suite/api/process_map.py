# Copyright (c) 2026, Neotec Integrated Solutions
"""Live figures for the GRC Process Map: open and overdue records per DocType, counted with the user's own permissions."""

import frappe
from frappe.utils import nowdate

# "open" = still needs someone's attention; "overdue" = open and past its date
OPEN = {
	"GRC Auditable Entity": {"rotation_status": ["in", ["Overdue", "Never Audited"]], "is_group": 0},
	"GRC Audit Plan": {"status": ["in", ["Draft", "Under CAE Review", "Submitted to Committee"]]},
	"GRC Audit Engagement": {"status": ["in", ["Planning", "Fieldwork", "Reporting", "Follow-up"]]},
	"GRC Audit Interview": {"status": "Planned"},
	"GRC Audit Procedure": {"status": ["in", ["Not Started", "In Progress", "Ready for Review"]]},
	"GRC Evidence Request": {"status": ["in", ["Open", "Submitted"]]},
	"GRC Evidence": {"status": ["in", ["Expiring", "Expired"]]},
	"GRC Audit Analytic": {"status": "Run"},
	"GRC Audit Workpaper": {"status": ["!=", "Signed Off"]},
	"GRC Finding": {"status": ["not in", ["Closed", "Risk Accepted"]]},
	"GRC Action": {"status": ["not in", ["Closed", "Cancelled"]]},
	"GRC Audit Report": {"status": ["in", ["Draft", "Manager Review", "CAE Approved"]]},
	"GRC Monitoring Alert": {"status": ["in", ["New", "Investigating"]]},
	"GRC QA Review": {"status": "Draft"},
	"GRC Audit Committee Meeting": {"status": ["in", ["Planned", "Pack in Preparation", "Pack Approved"]]},
	"GRC Board Oversight Item": {"status": ["in", ["Due Soon", "Overdue", "Not Started"]]},
	"GRC Self Assessment": {"status": "Launched"},
	"GRC Regulatory Change": {"status": ["in", ["New", "Assessing", "Actions Planned"]]},
	"GRC Risk": {"status": ["!=", "Closed"]},
	"GRC Emerging Risk": {"status": "Watching"},
	"GRC Risk Acceptance": {"status": "Pending"},
	"GRC Control": {"status": ["in", ["Draft", "Designed"]]},
	"GRC Policy": {"status": ["in", ["Draft", "Under Review", "Approved"]]},
	"GRC Policy Acknowledgement": {"status": "Pending"},
	"GRC Assessment": {"status": ["!=", "Completed"]},
	"GRC Incident": {"status": ["!=", "Closed"]},
	"GRC Data Subject Request": {"status": ["not in", ["Completed", "Rejected"]]},
	"GRC Business Impact Analysis": {"status": "Draft"},
	"GRC Continuity Plan": {"status": "Draft"},
	"GRC Exercise": {"status": "Planned"},
	"GRC Continuity Invocation": {"status": ["!=", "Stood Down"]},
	"GRC Management Review": {"status": "Scheduled"},
	"GRC Third Party": {"status": ["in", ["Onboarding", "Under Review"]]},
	"GRC Vendor Assessment": {"status": ["!=", "Completed"]},
	"GRC Vulnerability": {"status": ["in", ["Open", "In Remediation"]]},
	"GRC Assessment Campaign": {"status": ["in", ["Draft", "Launched"]]},
	"GRC Journey": {"status": "Active"},
	"GRC Third Party Contract": {"status": "Expiring"},
	"GRC Security Objective": {"status": ["in", ["Planned", "On Track", "At Risk"]]},
	"GRC Responsibility Matrix": {"status": "Draft"},
	"GRC Context Issue": {"status": "Active"},
}
DUE = {"GRC Auditable Entity": "next_audit_due", "GRC Audit Engagement": "end_date", "GRC Audit Procedure": "due_date",
	"GRC Evidence Request": "due_date", "GRC Finding": "due_date", "GRC Action": "due_date", "GRC Board Oversight Item": "next_due_on",
	"GRC Self Assessment": "due_date", "GRC Regulatory Change": "effective_on", "GRC Risk": "next_review_date",
	"GRC Policy": "next_review_date", "GRC Policy Acknowledgement": "due_date", "GRC Assessment": "end_date",
	"GRC Incident": "notify_deadline", "GRC Data Subject Request": "due_date", "GRC Vulnerability": "due_date",
	"GRC Assessment Campaign": "due_date", "GRC Journey": "target_date", "GRC Third Party Contract": "end_date",
	"GRC Security Objective": "target_date", "GRC Context Issue": "next_review"}


def _count(doctype, filters):
	return frappe.get_list(doctype, filters=filters, fields=["count(name) as n"], limit_page_length=1)[0].n or 0


@frappe.whitelist()
def get_counts(doctypes):
	doctypes = frappe.parse_json(doctypes) if isinstance(doctypes, str) else doctypes
	out = {}
	for dt in set(doctypes or []):
		if not frappe.db.exists("DocType", dt) or not frappe.has_permission(dt, "read"):
			continue
		try:
			meta = frappe.get_meta(dt)
			row = {"total": _count(dt, {}), "can_create": 1 if frappe.has_permission(dt, "create") else 0}
			flt = {k: v for k, v in OPEN.get(dt, {}).items() if meta.has_field(k)}
			if flt:
				row["open"] = _count(dt, flt)
				due = DUE.get(dt)
				if due and meta.has_field(due):
					row["overdue"] = _count(dt, dict(flt, **{due: ["<", nowdate()]}))
			out[dt] = row
		except Exception:
			frappe.log_error(title=f"Process map count failed: {dt}")
	return out
