"""One row per control, one column per framework: implement a control once, show the requirements it meets everywhere."""

import frappe
from frappe import _
from frappe.utils import cint


def execute(filters=None):
	f = frappe._dict(filters or {})
	fw_filter = {"is_active": 1}
	if f.frameworks:
		chosen = [x.strip() for x in (f.frameworks if isinstance(f.frameworks, list) else str(f.frameworks).split(",")) if x.strip()]
		if chosen:
			fw_filter["name"] = ("in", chosen)
	frameworks = frappe.get_all("GRC Framework", filters=fw_filter, fields=["name", "framework_code", "title"], order_by="framework_code asc")
	cond = {"status": ("!=", "Retired")}
	for key in ("domain", "status", "control_owner"):
		if f.get(key):
			cond[key] = f.get(key)
	controls = frappe.get_list("GRC Control", filters=cond, fields=["name", "control_code", "title", "domain", "status", "is_key_control"],
		order_by="control_code asc", limit_page_length=0)
	rows = frappe.get_all("GRC Control Mapping", filters={"parenttype": "GRC Control", "parent": ("in", [c.name for c in controls] or [""]),
		"framework": ("in", [x.name for x in frameworks] or [""])}, fields=["parent", "framework", "requirement"])
	refs = dict(frappe.get_all("GRC Requirement", filters={"name": ("in", list({m.requirement for m in rows}) or [""])},
		fields=["name", "ref_id"], as_list=True))
	maps = {}
	for m in rows:
		maps.setdefault(m.parent, {}).setdefault(m.framework, []).append(refs.get(m.requirement) or m.requirement)
	key = lambda fw: "fw_" + frappe.scrub(fw)  # noqa: E731
	data = []
	for c in controls:
		row = dict(c, frameworks_met=0, requirements_met=0)
		for fw in frameworks:
			refs = sorted(set(maps.get(c.name, {}).get(fw.name, [])))
			row[key(fw.name)] = ", ".join(refs)
			row["frameworks_met"] += 1 if refs else 0
			row["requirements_met"] += len(refs)
		if cint(f.only_unmapped) and row["frameworks_met"]:
			continue
		data.append(row)
	cols = [
		{"fieldname": "control_code", "label": _("Control"), "fieldtype": "Data", "width": 110},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 240},
		{"fieldname": "domain", "label": _("Domain"), "fieldtype": "Data", "width": 110},
		{"fieldname": "status", "label": _("Lifecycle"), "fieldtype": "Data", "width": 90},
		{"fieldname": "frameworks_met", "label": _("Frameworks"), "fieldtype": "Int", "width": 90},
		{"fieldname": "requirements_met", "label": _("Requirements"), "fieldtype": "Int", "width": 100},
	] + [{"fieldname": key(fw.name), "label": fw.framework_code, "fieldtype": "Data", "width": 150} for fw in frameworks]
	reqs = sum(r["requirements_met"] for r in data)
	summary = [
		{"label": _("Controls"), "value": len(data), "indicator": "blue"},
		{"label": _("Frameworks"), "value": len(frameworks), "indicator": "blue"},
		{"label": _("Requirements met by these controls"), "value": reqs, "indicator": "green"},
		{"label": _("Average frameworks per control"), "value": round(sum(r["frameworks_met"] for r in data) / len(data), 1) if data else 0,
			"indicator": "green"},
	]
	return cols, data, None, None, summary
