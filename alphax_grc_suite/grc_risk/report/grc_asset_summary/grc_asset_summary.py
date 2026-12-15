# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _

GROUPS = {"Asset Type": "asset_type", "Classification": "classification", "Hosting": "hosting", "Criticality": "criticality",
	"Department": "department", "Company": "company"}


def execute(filters=None):
	f = frappe._dict(filters or {})
	field = GROUPS.get(f.group_by or "Asset Type", "asset_type")
	cond = {"status": ("!=", "Retired")} if not f.include_retired else {}
	if f.company:
		cond["company"] = f.company
	rows = frappe.get_list("GRC Asset", filters=cond, fields=["name", field + " as grp", "criticality", "classification", "asset_owner",
		"contains_personal_data", "contains_sensitive_data", "residency_issue", "hosting"], limit_page_length=0)
	by = {}
	for r in rows:
		k = r.grp or _("(not set)")
		g = by.setdefault(k, frappe._dict(group=k, assets=0, critical=0, personal=0, sensitive=0, residency=0, no_owner=0, unclassified=0,
			outside=0))
		g.assets += 1
		g.critical += 1 if r.criticality in ("High", "Critical") else 0
		g.personal += 1 if r.contains_personal_data else 0
		g.sensitive += 1 if r.contains_sensitive_data else 0
		g.residency += 1 if r.residency_issue else 0
		g.no_owner += 0 if r.asset_owner else 1
		g.unclassified += 0 if r.classification else 1
		g.outside += 1 if "Outside" in (r.hosting or "") else 0
	data = sorted(by.values(), key=lambda x: -x.assets)
	cols = [
		{"fieldname": "group", "label": _(f.group_by or "Asset Type"), "fieldtype": "Data", "width": 200},
		{"fieldname": "assets", "label": _("Assets"), "fieldtype": "Int", "width": 80},
		{"fieldname": "critical", "label": _("High/Critical"), "fieldtype": "Int", "width": 100},
		{"fieldname": "personal", "label": _("Personal Data"), "fieldtype": "Int", "width": 110},
		{"fieldname": "sensitive", "label": _("Sensitive Personal Data"), "fieldtype": "Int", "width": 150},
		{"fieldname": "outside", "label": _("Hosted Outside Kingdom"), "fieldtype": "Int", "width": 150},
		{"fieldname": "residency", "label": _("Data Residency Issues"), "fieldtype": "Int", "width": 140},
		{"fieldname": "unclassified", "label": _("Unclassified"), "fieldtype": "Int", "width": 100},
		{"fieldname": "no_owner", "label": _("No Owner"), "fieldtype": "Int", "width": 90},
	]
	chart = {"data": {"labels": [d.group for d in data[:12]], "datasets": [{"name": _("Assets"), "values": [d.assets for d in data[:12]]},
		{"name": _("High/Critical"), "values": [d.critical for d in data[:12]]}]}, "type": "bar"}
	summary = [{"label": _("Assets"), "value": len(rows), "indicator": "blue"},
		{"label": _("Data Residency Issues"), "value": sum(d.residency for d in data), "indicator": "red" if any(d.residency for d in data) else "green"},
		{"label": _("Unclassified"), "value": sum(d.unclassified for d in data), "indicator": "orange"},
		{"label": _("No Owner"), "value": sum(d.no_owner for d in data), "indicator": "orange"}]
	return cols, data, None, chart, summary
