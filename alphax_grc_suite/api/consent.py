# Copyright (c) 2026, Neotec Integrated Solutions
"""PDPL consent API for websites, apps and branch systems (GRC Integration role or privacy staff).

POST alphax_grc_suite.api.consent.record   {purpose, subject_id, subject_name?, channel?, language?, proof?}
POST alphax_grc_suite.api.consent.withdraw {purpose, subject_id, reason?}
GET  alphax_grc_suite.api.consent.status   {subject_id}  -> current consent per purpose
"""

import frappe
from frappe import _

ROLES = {"System Manager", "GRC Manager", "Data Protection Officer", "GRC Integration"}


def _guard():
	if not ROLES & set(frappe.get_roles()):
		frappe.throw(_("Not permitted."), frappe.PermissionError)


def _current(purpose, subject_id):
	return frappe.get_all("GRC Consent Record", filters={"purpose": purpose, "subject_id": subject_id, "status": "Given"},
		pluck="name", order_by="given_on desc", limit=1)


@frappe.whitelist(methods=["POST"])
def record(purpose, subject_id, subject_name=None, channel="API", language="Arabic", proof=None):
	_guard()
	cur = _current(purpose, subject_id)
	version = frappe.db.get_value("GRC Consent Purpose", purpose, "version")
	if cur and frappe.db.get_value("GRC Consent Record", cur[0], "purpose_version") == version:
		return {"name": cur[0], "status": "Given", "existing": True}
	for old in cur:
		doc = frappe.get_doc("GRC Consent Record", old)
		doc.status, doc.withdrawal_reason = "Withdrawn", _("Replaced by consent to wording version {0}").format(version)
		doc.save(ignore_permissions=True)
	doc = frappe.get_doc({"doctype": "GRC Consent Record", "purpose": purpose, "subject_id": subject_id, "subject_name": subject_name,
		"channel": channel, "language": language, "proof": proof}).insert(ignore_permissions=True)
	return {"name": doc.name, "status": doc.status, "expires_on": doc.expires_on}


@frappe.whitelist(methods=["POST"])
def withdraw(purpose, subject_id, reason=None):
	_guard()
	names = _current(purpose, subject_id)
	for n in names:
		doc = frappe.get_doc("GRC Consent Record", n)
		doc.status, doc.withdrawal_reason = "Withdrawn", reason
		doc.save(ignore_permissions=True)
	return {"withdrawn": len(names)}


@frappe.whitelist()
def status(subject_id):
	_guard()
	out = {}
	for r in frappe.get_all("GRC Consent Record", filters={"subject_id": subject_id}, fields=["purpose", "status", "given_on", "expires_on", "purpose_version"],
			order_by="given_on desc"):
		out.setdefault(r.purpose, r)
	return out
