# Copyright (c) 2026, Neotec Integrated Solutions
"""Continuous monitoring: failed checks become alerts that are investigated, classified and decided."""

import json

import frappe
from frappe import _
from frappe.utils import cint, now_datetime

from alphax_grc_suite.internal_audit import settings as S


def _entity_for_control(control):
	if not control:
		return None
	return frappe.db.get_value("GRC Entity Control Link", {"control": control, "parenttype": "GRC Auditable Entity"}, "parent")


def on_check_run(doc, method=None):
	if doc.status != "Fail" or not cint(S.get("ia_alerts_from_checks")):
		return
	try:
		chk = frappe.db.get_value("GRC Check", doc.check, ["title", "severity", "control"], as_dict=True) or frappe._dict()
		details = doc.details or "{}"
		existing = frappe.db.get_value("GRC Monitoring Alert", {"check": doc.check, "status": ["in", ["New", "Investigating"]]})
		if existing:
			a = frappe.get_doc("GRC Monitoring Alert", existing)
			a.check_run = doc.name
			a.transactions = details[:60000]
			a.add_comment("Info", _("Check failed again on {0}: {1} violation(s)").format(doc.run_on, doc.violations))
			a.flags.ignore_permissions = True
			a.save()
			return
		frappe.get_doc({"doctype": "GRC Monitoring Alert", "title": f"{chk.title or doc.check}: {cint(doc.violations)} violation(s)"[:140],
			"source": "Automated Check", "check": doc.check, "check_run": doc.name, "severity": chk.severity or "Medium",
			"control": chk.control, "auditable_entity": _entity_for_control(chk.control), "raised_on": doc.run_on or now_datetime(),
			"transactions": details[:60000], "status": "New"}).insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(title=f"Monitoring alert creation failed for {doc.name}")


def validate(doc):
	if doc.classification == "Known Issue Recurrence" and not doc.existing_finding:
		frappe.throw(_("Link the finding this alert repeats."))
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if doc.decision and (not before or before.decision != doc.decision):
		doc.decided_by, doc.decided_on = frappe.session.user, now_datetime()
	if doc.status == "Closed":
		if doc.classification == "Not Classified" or not doc.decision:
			frappe.throw(_("Classify the alert and record a decision before closing it."))
	elif doc.classification != "Not Classified" and doc.status == "New":
		doc.status = "Investigating"


@frappe.whitelist()
def raise_observation(alert):
	a = frappe.get_doc("GRC Monitoring Alert", alert)
	a.check_permission("write")
	if a.linked_finding:
		return a.linked_finding
	recs = 0
	try:
		data = json.loads(a.transactions or "{}")
		recs = len(data.get("records") or data.get("violations") or []) if isinstance(data, dict) else len(data)
	except Exception:
		pass
	f = frappe.get_doc({"doctype": "GRC Finding", "title": a.title[:140], "severity": a.severity, "source_type": "Automated Check",
		"source_doctype": "GRC Monitoring Alert", "source_name": a.name, "control": a.control, "auditable_entity": a.auditable_entity,
		"is_draft_observation": 1, "recurrence_of": a.existing_finding,
		"condition": (a.investigation_notes or _("Continuous monitoring identified exceptions.")) + (f"\n{recs} record(s) affected." if recs else "")})
	f.insert()
	a.db_set({"linked_finding": f.name, "decision": "Raise Draft Observation", "decided_by": frappe.session.user, "decided_on": now_datetime()})
	return f.name


@frappe.whitelist()
def feed_risk_assessment(alert):
	from alphax_grc_suite.internal_audit.universe import flag_rerate

	a = frappe.get_doc("GRC Monitoring Alert", alert)
	a.check_permission("write")
	if not a.auditable_entity:
		frappe.throw(_("Set the auditable entity first."))
	flag_rerate(a.auditable_entity, _("Monitoring alert {0}: {1}").format(a.name, a.classification))
	a.db_set({"decision": "Feed Risk Assessment", "decided_by": frappe.session.user, "decided_on": now_datetime()})
	return a.auditable_entity
