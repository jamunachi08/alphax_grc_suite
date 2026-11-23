import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {"status": ("!=", "Retired")}
	if f.domain:
		cond["domain"] = f.domain
	if f.key_only:
		cond["is_key_control"] = 1
	rows = frappe.get_list("GRC Control", filters=cond, fields=["name", "title", "domain", "status", "control_owner",
		"is_key_control", "design_effectiveness", "operating_effectiveness", "effectiveness_pct", "last_tested_on",
		"next_test_due", "last_check_status", "mapped_frameworks"], order_by="effectiveness_pct asc, name asc", limit_page_length=0)
	ev = dict(frappe.db.sql("""select control, count(*) from `tabGRC Evidence` where status in ('Valid','Expiring')
		and review_status!='Rejected' and ifnull(control,'')!='' group by control"""))
	risks = dict(frappe.db.sql("""select control, count(distinct parent) from `tabGRC Risk Control`
		where parenttype='GRC Risk' group by control"""))
	for r in rows:
		r.evidence = ev.get(r.name, 0)
		r.risks = risks.get(r.name, 0)
	cols = [
		{"fieldname": "name", "label": _("Control"), "fieldtype": "Link", "options": "GRC Control", "width": 110},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 260},
		{"fieldname": "domain", "label": _("Domain"), "fieldtype": "Data", "width": 110},
		{"fieldname": "status", "label": _("Lifecycle"), "fieldtype": "Data", "width": 100},
		{"fieldname": "is_key_control", "label": _("Key"), "fieldtype": "Check", "width": 50},
		{"fieldname": "design_effectiveness", "label": _("Design"), "fieldtype": "Data", "width": 130},
		{"fieldname": "operating_effectiveness", "label": _("Operating"), "fieldtype": "Data", "width": 130},
		{"fieldname": "effectiveness_pct", "label": _("Score %"), "fieldtype": "Percent", "width": 80},
		{"fieldname": "evidence", "label": _("Valid Evidence"), "fieldtype": "Int", "width": 90},
		{"fieldname": "risks", "label": _("Risks Mitigated"), "fieldtype": "Int", "width": 90},
		{"fieldname": "last_check_status", "label": _("Last Automated Check"), "fieldtype": "Data", "width": 220},
		{"fieldname": "next_test_due", "label": _("Next Test"), "fieldtype": "Date", "width": 100},
		{"fieldname": "mapped_frameworks", "label": _("Frameworks"), "fieldtype": "Data", "width": 220},
	]
	return cols, rows
