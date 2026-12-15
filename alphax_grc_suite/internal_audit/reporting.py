# Copyright (c) 2026, Neotec Integrated Solutions
"""Audit reports: compile findings, manager review, CAE approval, issue and hand-off to follow-up."""

import frappe
from frappe import _
from frappe.utils import cint, now_datetime, today

from alphax_grc_suite.internal_audit import CAE_ROLES, IA_MANAGERS, require
from alphax_grc_suite.internal_audit import settings as S


def engagement_findings(engagement):
	a = frappe.get_all("GRC Finding", filters={"engagement": engagement, "is_draft_observation": 0}, pluck="name")
	b = frappe.get_all("GRC Finding", filters={"source_doctype": "GRC Audit Engagement", "source_name": engagement,
		"is_draft_observation": 0}, pluck="name")
	return list(dict.fromkeys(a + b))


def validate(doc):
	counts = {"Critical": 0, "High": 0, "Medium": 0, "Low": 0}
	accepted = []
	for r in doc.findings:
		sev = r.severity or frappe.db.get_value("GRC Finding", r.finding, "severity")
		if sev in counts:
			counts[sev] += 1
		if r.risk_accepted:
			accepted.append(f"{r.finding}: {r.finding_title or ''}")
	doc.critical_count, doc.high_count, doc.medium_count, doc.low_count = (counts[k] for k in ("Critical", "High", "Medium", "Low"))
	doc.accepted_risks = "\n".join(accepted) or None
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if before and before.status != doc.status and not doc.flags.status_by_method:
		frappe.throw(_("Change the report status with the review buttons."))
	if before and before.status == "Issued" and not doc.flags.status_by_method:
		frappe.throw(_("An issued report cannot be edited. Create a new report version instead."))


@frappe.whitelist()
def pull_findings(report):
	doc = frappe.get_doc("GRC Audit Report", report)
	doc.check_permission("write")
	have = {r.finding for r in doc.findings}
	added = 0
	for name in engagement_findings(doc.engagement):
		if name in have:
			continue
		f = frappe.db.get_value("GRC Finding", name, ["management_response", "finding_owner", "due_date", "status"], as_dict=True)
		act = frappe.db.get_value("GRC Action", {"reference_doctype": "GRC Finding", "reference_name": name},
			["action_owner", "due_date"], as_dict=True, order_by="due_date asc") or {}
		doc.append("findings", {"finding": name, "management_response": f.management_response,
			"action_owner": act.get("action_owner") or f.finding_owner, "target_date": act.get("due_date") or f.due_date,
			"risk_accepted": 1 if f.status == "Risk Accepted" else 0})
		added += 1
	order = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3, "Observation": 4}
	doc.findings.sort(key=lambda r: order.get(frappe.db.get_value("GRC Finding", r.finding, "severity"), 5))
	for i, r in enumerate(doc.findings, 1):
		r.idx = i
	doc.save()
	return added


def _set_status(doc, status, **values):
	doc.flags.status_by_method = True
	doc.status = status
	doc.update(values)
	doc.save(ignore_permissions=True)
	return doc.status


@frappe.whitelist()
def send_for_review(report):
	doc = frappe.get_doc("GRC Audit Report", report)
	doc.check_permission("write")
	if doc.status != "Draft":
		frappe.throw(_("Only a draft can be sent for review."))
	if not doc.findings and not doc.overall_rating:
		frappe.throw(_("Add findings or an overall conclusion first."))
	return _set_status(doc, "Manager Review")


@frappe.whitelist()
def manager_review(report, decision="approve", note=None):
	require(IA_MANAGERS, _("review audit reports"))
	doc = frappe.get_doc("GRC Audit Report", report)
	if doc.status != "Manager Review":
		frappe.throw(_("The report is not awaiting manager review."))
	if decision == "return":
		doc.add_comment("Comment", _("Returned by manager: {0}").format(note or ""))
		return _set_status(doc, "Draft")
	doc.add_comment("Info", _("Draft and finding ratings reviewed by audit manager"))
	return _set_status(doc, "Manager Review", reviewed_by=frappe.session.user, reviewed_on=now_datetime())


@frappe.whitelist()
def cae_approve(report):
	require(CAE_ROLES, _("approve audit reports"))
	doc = frappe.get_doc("GRC Audit Report", report)
	if doc.status != "Manager Review" or not doc.reviewed_by:
		frappe.throw(_("The audit manager must review the report first."))
	if not doc.overall_rating or not (doc.conclusion or "").strip():
		frappe.throw(_("Record the overall conclusion and its rating before approval (GIAS 14.5)."))
	return _set_status(doc, "CAE Approved", approved_by=frappe.session.user, approved_on=now_datetime())


@frappe.whitelist()
def issue(report):
	doc = frappe.get_doc("GRC Audit Report", report)
	require(CAE_ROLES | {"Audit Manager"}, _("issue audit reports"))
	if doc.status != "CAE Approved":
		frappe.throw(_("Only a CAE-approved report can be issued."))
	if cint(S.get("ia_report_requires_actions")):
		missing = [r.finding for r in doc.findings if not r.risk_accepted and not frappe.db.exists("GRC Action",
			{"reference_doctype": "GRC Finding", "reference_name": r.finding, "status": ["!=", "Cancelled"]})]
		if missing:
			frappe.throw(_("Agree a management action plan (or record risk acceptance) for: {0}").format(", ".join(missing)))
	escalate = []
	for r in doc.findings:
		f = frappe.get_doc("GRC Finding", r.finding)
		if r.management_response and not f.management_response:
			f.management_response = r.management_response
		if r.risk_accepted:
			above = f.risk and frappe.db.get_value("GRC Risk", f.risk, "above_tolerance")
			if above or f.severity in ("Critical", "High"):
				f.accepted_risk_escalated = 1
				escalate.append(f.name)
		elif f.status == "Open":
			f.status = "Action Planned"
		f.flags.ignore_permissions = True
		f.save()
	_set_status(doc, "Issued", issued_on=now_datetime())
	frappe.db.set_value("GRC Audit Engagement", doc.engagement, {"audit_report": doc.name, "final_report_date": today(),
		"status": "Follow-up"})
	if escalate:
		_notify_escalation(doc, escalate)
	return {"status": doc.status, "escalated": escalate}


def _notify_escalation(doc, findings):
	users = frappe.get_all("Has Role", filters={"role": ["in", ["Chief Audit Executive", "Audit Committee Member"]], "parenttype": "User"},
		pluck="parent", distinct=True)
	msg = _("Report {0} was issued with management accepting the risk on {1}. Under GIAS 11.5 the CAE escalates accepted risk above tolerance to the board.").format(doc.name, ", ".join(findings))
	for u in users:
		frappe.get_doc({"doctype": "Notification Log", "for_user": u, "type": "Alert", "document_type": doc.doctype,
			"document_name": doc.name, "subject": msg}).insert(ignore_permissions=True)
