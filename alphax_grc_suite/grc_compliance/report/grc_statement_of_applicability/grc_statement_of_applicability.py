import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	if not f.assessment:
		return [], []
	doc = frappe.get_doc("GRC Assessment", f.assessment)
	doc.check_permission("read")
	rows = []
	for it in doc.items:
		applicable = it.status != "Not Applicable"
		rows.append({
			"ref_id": it.ref_id, "title": it.requirement_title, "applicable": "Yes" if applicable else "No",
			"justification": it.justification or (_("Required to treat identified risks and obligations") if applicable else ""),
			"status": it.status, "controls": it.mapped_controls, "evidence": it.evidence_count,
		})
	cols = [
		{"fieldname": "ref_id", "label": _("Control"), "fieldtype": "Data", "width": 80},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 280},
		{"fieldname": "applicable", "label": _("Applicable"), "fieldtype": "Data", "width": 90},
		{"fieldname": "justification", "label": _("Justification for inclusion / exclusion"), "fieldtype": "Data", "width": 320},
		{"fieldname": "status", "label": _("Implementation"), "fieldtype": "Data", "width": 150},
		{"fieldname": "controls", "label": _("Implemented by"), "fieldtype": "Data", "width": 200},
		{"fieldname": "evidence", "label": _("Evidence"), "fieldtype": "Int", "width": 80},
	]
	return cols, rows, _("{0} — {1} · compliance {2}%").format(doc.title, doc.framework, doc.compliance_pct)
