# Copyright (c) 2026, Neotec Integrated Solutions
"""Predictive view of key risk indicators: least-squares trend on recent readings, projected forward, flagged when
the projection crosses the amber or red threshold."""
import frappe
from frappe import _
from frappe.utils import cint, flt


def _trend(values):
	n = len(values)
	xs = list(range(n))
	mx, my = sum(xs) / n, sum(values) / n
	den = sum((x - mx) ** 2 for x in xs) or 1
	slope = sum((x - mx) * (y - my) for x, y in zip(xs, values)) / den
	return slope, my - slope * mx


def execute(filters=None):
	f = frappe._dict(filters or {})
	ahead = cint(f.periods_ahead) or 3
	rows = []
	for k in frappe.get_list("GRC KRI", fields=["name", "kri_name", "risk", "direction", "amber_threshold", "red_threshold", "current_value", "current_status"],
		limit_page_length=0):
		vals = [flt(r.value) for r in frappe.get_all("GRC KRI Reading", filters={"parent": k.name, "parenttype": "GRC KRI"},
			fields=["value", "reading_date"], order_by="reading_date asc")][-12:]
		if len(vals) < 3:
			continue
		slope, icpt = _trend(vals)
		proj = round(slope * (len(vals) - 1 + ahead) + icpt, 2)
		worse_up = (k.direction or "Higher is Worse") == "Higher is Worse"
		def breached(v, thr):
			return thr not in (None, 0) and ((v >= flt(thr)) if worse_up else (v <= flt(thr)))
		status = "Red" if breached(proj, k.red_threshold) else "Amber" if breached(proj, k.amber_threshold) else "Green"
		direction = "worsening" if (slope > 0) == worse_up and abs(slope) > 1e-9 else ("improving" if abs(slope) > 1e-9 else "flat")
		rows.append(frappe._dict(kri=k.name, kri_name=k.kri_name, risk=k.risk, readings=len(vals), current=k.current_value,
			current_status=k.current_status, slope=round(slope, 3), trend=direction, projected=proj, projected_status=status,
			early_warning=1 if status != "Green" and k.current_status == "Green" else 0))
	rows.sort(key=lambda r: (-r.early_warning, {"Red": 0, "Amber": 1, "Green": 2}[r.projected_status]))
	cols = [
		{"fieldname": "kri", "label": _("KRI"), "fieldtype": "Link", "options": "GRC KRI", "width": 120},
		{"fieldname": "kri_name", "label": _("Indicator"), "fieldtype": "Data", "width": 220},
		{"fieldname": "risk", "label": _("Risk"), "fieldtype": "Link", "options": "GRC Risk", "width": 110},
		{"fieldname": "readings", "label": _("Readings"), "fieldtype": "Int", "width": 80},
		{"fieldname": "current", "label": _("Current"), "fieldtype": "Float", "width": 90},
		{"fieldname": "current_status", "label": _("Now"), "fieldtype": "Data", "width": 70},
		{"fieldname": "trend", "label": _("Trend"), "fieldtype": "Data", "width": 90},
		{"fieldname": "projected", "label": _("Projected"), "fieldtype": "Float", "width": 90},
		{"fieldname": "projected_status", "label": _("Projected Status"), "fieldtype": "Data", "width": 110},
		{"fieldname": "early_warning", "label": _("Early Warning"), "fieldtype": "Check", "width": 100},
	]
	summary = [{"value": sum(r.early_warning for r in rows), "label": _("Green today, projected to breach"), "datatype": "Int", "indicator": "Orange"}]
	return cols, rows, None, None, summary
