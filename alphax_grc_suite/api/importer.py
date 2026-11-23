"""CSV/XLSX import for framework catalogs and control-to-requirement mappings.

Requirements file columns (header row required):
	ref_id, title, parent_ref, level, is_group, description, guidance, evidence_hint, title_ar, theme
Mappings file columns:
	control_code, framework, ref_id, coverage
Re-importing updates existing rows (idempotent).
"""

import csv
import io

import frappe
from frappe import _
from frappe.utils import cint
from frappe.utils.file_manager import get_file

from alphax_grc_suite.grc_governance.doctype.grc_requirement.grc_requirement import requirement_name

REQ_FIELDS = ("title", "level", "description", "guidance", "evidence_hint", "title_ar", "theme")
LEVELS = {"Domain", "Subdomain", "Clause", "Control", "Sub-control", "Article", "Obligation", "Category"}


def _rows(file_url):
	_name, content = get_file(file_url)
	if file_url.lower().endswith(".xlsx"):
		from frappe.utils.xlsxutils import read_xlsx_file_from_attached_file

		data = read_xlsx_file_from_attached_file(fcontent=content)
		header = [str(h or "").strip().lower() for h in data[0]]
		return [dict(zip(header, [("" if v is None else str(v)) for v in row])) for row in data[1:] if any(row)]
	if isinstance(content, bytes):
		content = content.decode("utf-8-sig")
	reader = csv.DictReader(io.StringIO(content))
	return [{(k or "").strip().lower(): (v or "").strip() for k, v in r.items()} for r in reader]


@frappe.whitelist()
def import_requirements(framework, file_url):
	frappe.has_permission("GRC Requirement", "create", throw=True)
	rows = _rows(file_url)
	if not rows or "ref_id" not in rows[0] or "title" not in rows[0]:
		frappe.throw(_("The file needs at least the columns ref_id and title."))
	created = updated = 0
	for seq, row in enumerate(rows, start=1):
		ref = row.get("ref_id")
		if not ref:
			continue
		values = {k: row.get(k) for k in REQ_FIELDS if row.get(k)}
		if values.get("level") and values["level"] not in LEVELS:
			values["level"] = "Control"
		values["is_group"] = cint(row.get("is_group"))
		values["sequence"] = seq
		name = requirement_name(framework, ref)
		if frappe.db.exists("GRC Requirement", name):
			frappe.db.set_value("GRC Requirement", name, values)
			updated += 1
		else:
			frappe.get_doc({"doctype": "GRC Requirement", "framework": framework, "ref_id": ref, **values}).insert()
			created += 1
	# second pass: parents (rows may reference parents defined later)
	for row in rows:
		if row.get("ref_id") and row.get("parent_ref"):
			parent = requirement_name(framework, row["parent_ref"])
			if frappe.db.exists("GRC Requirement", parent):
				frappe.db.set_value("GRC Requirement", requirement_name(framework, row["ref_id"]), "parent_requirement", parent)
	frappe.get_doc("GRC Framework", framework).save()
	return {"created": created, "updated": updated}


@frappe.whitelist()
def import_mappings(file_url):
	frappe.has_permission("GRC Control", "write", throw=True)
	rows = _rows(file_url)
	added, missing = 0, []
	by_control = {}
	for row in rows:
		by_control.setdefault(row.get("control_code"), []).append(row)
	for code, items in by_control.items():
		if not code or not frappe.db.exists("GRC Control", code):
			missing.append(code)
			continue
		doc = frappe.get_doc("GRC Control", code)
		have = {m.requirement for m in doc.mappings}
		for r in items:
			req = requirement_name(r.get("framework"), r.get("ref_id"))
			if not frappe.db.exists("GRC Requirement", req):
				missing.append(req)
				continue
			if req not in have:
				doc.append("mappings", {"framework": r.get("framework"), "requirement": req,
					"coverage": r.get("coverage") if r.get("coverage") in ("Full", "Partial") else "Full"})
				have.add(req)
				added += 1
		doc.save()
	return {"added": added, "missing": missing[:50]}
