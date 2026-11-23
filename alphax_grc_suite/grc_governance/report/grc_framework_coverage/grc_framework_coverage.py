import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	if not f.framework:
		return [], []
	reqs = frappe.get_list("GRC Requirement", filters={"framework": f.framework, "is_group": 0},
		fields=["name", "ref_id", "title", "parent_requirement"], order_by="sequence asc", limit_page_length=0)
	maps = frappe.db.sql("""select m.requirement, m.coverage, c.name control, c.status, c.effectiveness_pct
		from `tabGRC Control Mapping` m join `tabGRC Control` c on c.name=m.parent
		where m.framework=%s and m.parenttype='GRC Control'""", f.framework, as_dict=True)
	by_req = {}
	for m in maps:
		by_req.setdefault(m.requirement, []).append(m)
	other = {}
	if f.compare_with:
		for row in frappe.db.sql("""select a.requirement src, b.requirement dst from `tabGRC Control Mapping` a
				join `tabGRC Control Mapping` b on a.parent=b.parent and b.framework=%s
				where a.framework=%s and a.parenttype='GRC Control' and b.parenttype='GRC Control'""",
				(f.compare_with, f.framework), as_dict=True):
			other.setdefault(row.src, set()).add(row.dst.split(" ", 1)[-1])
	out = []
	for r in reqs:
		ms = by_req.get(r.name, [])
		eff = round(max([m.effectiveness_pct or 0 for m in ms] or [0]), 1)
		state = "Not covered" if not ms else ("Covered" if any(m.coverage == "Full" for m in ms) else "Partially covered")
		if f.only_gaps and state == "Covered" and eff >= 50:
			continue
		out.append({"requirement": r.name, "ref_id": r.ref_id, "title": r.title, "state": state,
			"controls": ", ".join(m.control for m in ms), "best_effectiveness": eff,
			"implemented": sum(1 for m in ms if m.status in ("Implemented", "Operating")),
			"also_satisfies": ", ".join(sorted(other.get(r.name, [])))})
	cols = [
		{"fieldname": "requirement", "label": _("Requirement"), "fieldtype": "Link", "options": "GRC Requirement", "width": 170},
		{"fieldname": "ref_id", "label": _("Ref"), "fieldtype": "Data", "width": 80},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 300},
		{"fieldname": "state", "label": _("Coverage"), "fieldtype": "Data", "width": 120},
		{"fieldname": "controls", "label": _("Mapped Controls"), "fieldtype": "Data", "width": 220},
		{"fieldname": "implemented", "label": _("Implemented"), "fieldtype": "Int", "width": 90},
		{"fieldname": "best_effectiveness", "label": _("Best Eff. %"), "fieldtype": "Percent", "width": 90},
	]
	if f.compare_with:
		cols.append({"fieldname": "also_satisfies", "label": _("Also satisfies in {0}").format(f.compare_with), "fieldtype": "Data", "width": 220})
	covered = sum(1 for r in out if r["state"] != "Not covered")
	summary = [{"label": _("Requirements"), "value": len(out), "indicator": "blue"},
		{"label": _("Covered by controls"), "value": covered, "indicator": "green"},
		{"label": _("Gaps"), "value": len(out) - covered, "indicator": "red"}]
	return cols, out, None, None, summary
