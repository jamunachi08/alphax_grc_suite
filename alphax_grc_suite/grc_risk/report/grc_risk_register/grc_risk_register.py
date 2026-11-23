import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {"status": ("!=", "Closed")} if not f.include_closed else {}
	for key in ("category", "risk_owner", "residual_rating", "company", "department"):
		if f.get(key):
			cond[key] = f.get(key)
	if f.asset:
		cond["name"] = ("in", frappe.get_all("GRC Risk Asset", {"asset": f.asset, "parenttype": "GRC Risk"}, pluck="parent") or [""])
	rows = frappe.get_list("GRC Risk", filters=cond, fields=["name", "title", "category", "risk_owner", "status",
		"inherent_likelihood", "inherent_impact", "inherent_score", "inherent_rating", "preventive_effectiveness",
		"responsive_effectiveness", "residual_likelihood", "residual_impact", "residual_score", "residual_rating",
		"within_appetite", "treatment", "open_actions", "next_review_date"], order_by="residual_score desc, inherent_score desc")
	controls = {}
	for c in frappe.get_all("GRC Risk Control", filters={"parenttype": "GRC Risk", "parent": ("in", [r.name for r in rows] or [""])},
			fields=["parent", "control"]):
		controls.setdefault(c.parent, []).append(c.control)
	for r in rows:
		r.controls = ", ".join(controls.get(r.name, []))
		r.reduction = (r.inherent_score or 0) - (r.residual_score or 0)
	cols = [
		{"fieldname": "name", "label": _("Risk"), "fieldtype": "Link", "options": "GRC Risk", "width": 100},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 260},
		{"fieldname": "category", "label": _("Category"), "fieldtype": "Link", "options": "GRC Risk Category", "width": 120},
		{"fieldname": "risk_owner", "label": _("Owner"), "fieldtype": "Link", "options": "User", "width": 140},
		{"fieldname": "inherent_likelihood", "label": _("L"), "fieldtype": "Data", "width": 90},
		{"fieldname": "inherent_impact", "label": _("I"), "fieldtype": "Data", "width": 90},
		{"fieldname": "inherent_score", "label": _("Inherent"), "fieldtype": "Int", "width": 80},
		{"fieldname": "controls", "label": _("Controls"), "fieldtype": "Data", "width": 200},
		{"fieldname": "preventive_effectiveness", "label": _("Prev. eff. %"), "fieldtype": "Percent", "width": 90},
		{"fieldname": "responsive_effectiveness", "label": _("Resp. eff. %"), "fieldtype": "Percent", "width": 90},
		{"fieldname": "residual_score", "label": _("Residual"), "fieldtype": "Int", "width": 80},
		{"fieldname": "residual_rating", "label": _("Rating"), "fieldtype": "Data", "width": 80},
		{"fieldname": "reduction", "label": _("Reduction"), "fieldtype": "Int", "width": 80},
		{"fieldname": "within_appetite", "label": _("In Appetite"), "fieldtype": "Check", "width": 80},
		{"fieldname": "treatment", "label": _("Treatment"), "fieldtype": "Data", "width": 90},
		{"fieldname": "open_actions", "label": _("Open Actions"), "fieldtype": "Int", "width": 80},
		{"fieldname": "next_review_date", "label": _("Next Review"), "fieldtype": "Date", "width": 100},
	]
	ratings = {}
	for r in rows:
		ratings[r.residual_rating or "Unrated"] = ratings.get(r.residual_rating or "Unrated", 0) + 1
	order = [x for x in ("Critical", "High", "Medium", "Low", "Unrated") if x in ratings]
	chart = {"data": {"labels": order, "datasets": [{"name": _("Risks"), "values": [ratings[x] for x in order]}]},
		"type": "bar", "colors": ["#c0392b"]} if rows else None
	summary = [
		{"label": _("Risks"), "value": len(rows), "indicator": "blue"},
		{"label": _("Above appetite"), "value": sum(1 for r in rows if not r.within_appetite and r.residual_score), "indicator": "red"},
		{"label": _("Total reduction"), "value": sum(r.reduction for r in rows), "indicator": "green"},
	]
	return cols, rows, None, chart, summary
