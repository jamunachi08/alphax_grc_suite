# Copyright (c) 2026, Neotec Integrated Solutions
"""Adopt NCA policy / standard / procedure / form templates for a client or for the organisation."""

import frappe
from frappe import _

LIBRARIES = {"Policy": "GRC NCA Policy Library", "Standard": "GRC NCA Standard Library",
	"Procedure": "GRC NCA Procedure Library", "Form": "GRC NCA Form Library"}


def adopt_template_for_client(client, kind, template_code):
	lib = LIBRARIES.get(kind)
	if not lib:
		frappe.throw(_("Unknown template kind {0}").format(kind))
	t = frappe.db.get_value(lib, {"template_code": template_code}, ["template_code", "template_name", "ecc_controls"], as_dict=True)
	if not t:
		frappe.throw(_("Template {0} not found in {1}").format(template_code, lib))
	if kind in ("Policy", "Standard"):
		filters = {"title": t.template_name}
		if client:
			filters["client"] = client
		existing = frappe.db.get_value("GRC Policy", filters)
		if existing:
			return {"name": existing, "created": False}
		code = f"NCA-{t.template_code}" + (f"-{frappe.scrub(client).upper()[:12]}" if client else "")
		doc = frappe.get_doc({"doctype": "GRC Policy", "policy_code": code[:60], "title": t.template_name, "client": client,
			"document_type": kind, "version": "1.0", "status": "Draft",
			"policy_category": "Cybersecurity" if frappe.db.exists("GRC Policy Category", "Cybersecurity") else None,
			"change_summary": _("Adopted from the NCA template library ({0}); ECC controls {1}").format(t.template_code, t.ecc_controls or "-")})
	else:
		filters = {"document_title": t.template_name}
		if client:
			filters["client"] = client
		existing = frappe.db.get_value("GRC ISMS Document Register", filters)
		if existing:
			return {"name": existing, "created": False}
		doc = frappe.get_doc({"doctype": "GRC ISMS Document Register", "client": client, "document_title": t.template_name,
			"document_type": "Procedure" if kind == "Procedure" else "Template", "document_status": "Not Started",
			"clause_name": f"NCA ECC {t.ecc_controls or ''}".strip()[:140], "version": "1.0",
			"notes": _("Adopted from the NCA {0} library ({1})").format(kind.lower(), t.template_code)})
	doc.flags.ignore_permissions = True
	doc.flags.ignore_mandatory = True
	doc.insert()
	return {"name": doc.name, "created": True}


@frappe.whitelist()
def bulk_adopt(kind, template_codes, client=None):
	frappe.only_for(("GRC Manager", "GRC Analyst", "System Manager"))
	codes = frappe.parse_json(template_codes) if isinstance(template_codes, str) else template_codes
	created, errors = [], []
	for code in codes or []:
		try:
			r = adopt_template_for_client(client, kind, code)
			if r["created"]:
				created.append(r["name"])
		except Exception as e:
			errors.append({"code": code, "error": str(e)})
	return {"created": created, "errors": errors}
