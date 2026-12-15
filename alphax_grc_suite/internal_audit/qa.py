# Copyright (c) 2026, Neotec Integrated Solutions
"""Quality assurance against the Global Internal Audit Standards: automated engagement tests and conformance scoring."""

import frappe
from frappe import _
from frappe.utils import now_datetime, strip_html

from alphax_grc_suite.internal_audit import CAE_ROLES, require
from alphax_grc_suite.internal_audit.reporting import engagement_findings

C, P, N, NA = "Conforms", "Partially Conforms", "Does Not Conform", "Not Applicable"


def _ratio(ok, total, basis):
	if not total:
		return NA, basis + _(" (none in scope)")
	if ok == total:
		return C, f"{basis}: {ok}/{total}"
	return (P if ok else N), f"{basis}: {ok}/{total}"


def evaluate(key, eng):
	team = eng.get("team") or []
	findings = [frappe.get_doc("GRC Finding", n) for n in engagement_findings(eng.name)]
	report = frappe.get_doc("GRC Audit Report", eng.audit_report) if eng.get("audit_report") else None
	wps = frappe.get_all("GRC Audit Workpaper", filters={"engagement": eng.name}, fields=["name", "status", "prepared_by", "signed_off_by"])
	if key == "engagement_letter":
		return (C, _("Engagement letter issued on {0}").format(eng.letter_issued_on)) if eng.letter_issued_on else (N, _("No engagement letter recorded"))
	if key == "engagement_risks":
		return (C, _("Engagement risk assessment recorded")) if (eng.engagement_risks or "").strip() else (N, _("No engagement risk assessment"))
	if key == "objectives_scope":
		ok = bool((eng.objectives or "").strip()) + bool((eng.scope or "").strip())
		return _ratio(ok, 2, _("Objectives and scope recorded"))
	if key == "criteria":
		return (C, _("Criteria recorded")) if (eng.criteria or "").strip() else (N, _("No evaluation criteria"))
	if key == "resources":
		ok = bool(team) + bool(eng.budget_hours)
		return _ratio(ok, 2, _("Team and budget set"))
	if key == "work_programme":
		total = frappe.db.count("GRC Audit Procedure", {"engagement": eng.name})
		assigned = frappe.db.count("GRC Audit Procedure", {"engagement": eng.name, "assigned_to": ["is", "set"]})
		return _ratio(assigned, total, _("Procedures assigned")) if total else (N, _("No work programme"))
	if key == "independence":
		return _ratio(sum(1 for t in team if t.independence_confirmed), len(team), _("Independence confirmations"))
	if key == "documentation":
		return _ratio(sum(1 for w in wps if w.status == "Signed Off"), len(wps), _("Workpapers signed off"))
	if key == "review_supervision":
		return _ratio(sum(1 for w in wps if w.signed_off_by and w.signed_off_by != w.prepared_by), len(wps), _("Workpapers reviewed by someone other than the preparer"))
	if key == "finding_attributes":
		def full(f):
			return all((f.get(k) or "").strip() for k in ("condition", "criteria", "cause", "effect")) and bool(f.severity)
		return _ratio(sum(1 for f in findings if full(f)), len(findings), _("Findings with condition, criteria, cause, effect and rating"))
	if key == "recommendations_actions":
		def ok(f):
			has_action = frappe.db.exists("GRC Action", {"reference_doctype": "GRC Finding", "reference_name": f.name, "status": ["!=", "Cancelled"]})
			return bool((f.recommendation or "").strip()) and (has_action or f.status == "Risk Accepted")
		return _ratio(sum(1 for f in findings if ok(f)), len(findings), _("Findings with a recommendation and an agreed action or accepted risk"))
	if key == "conclusion":
		if not report:
			return N, _("No report yet")
		return (C, _("Overall conclusion: {0}").format(report.overall_rating)) if report.overall_rating and strip_html(report.conclusion or "").strip() else (N, _("Report has no overall conclusion"))
	if key == "final_communication":
		if not report:
			return N, _("No report yet")
		return (C, _("Report issued {0}").format(report.issued_on)) if report.status == "Issued" else (P, _("Report status: {0}").format(report.status))
	if key == "action_monitoring":
		acts = frappe.get_all("GRC Action", filters={"reference_doctype": "GRC Finding", "reference_name": ["in", [f.name for f in findings] or [""]],
			"status": ["!=", "Cancelled"]}, fields=["action_owner", "due_date"])
		return _ratio(sum(1 for a in acts if a.action_owner and a.due_date), len(acts), _("Actions with an owner and due date"))
	if key == "risk_acceptance":
		acc = [f for f in findings if f.status == "Risk Accepted" and f.severity in ("Critical", "High")]
		return _ratio(sum(1 for f in acc if f.accepted_risk_escalated), len(acc), _("High/critical accepted risks escalated"))
	return "", ""


def run(doc):
	if doc.review_type == "Periodic Self-Assessment":
		return _periodic(doc)
	if not doc.engagement:
		frappe.throw(_("Choose the engagement to review."))
	eng = frappe.get_doc("GRC Audit Engagement", doc.engagement)
	have = {l.standard: l for l in doc.lines}
	for s in frappe.get_all("GRC GIAS Standard", filters={"enabled": 1, "level": "Engagement"}, fields=["name", "automated_check"], order_by="name"):
		res, basis = evaluate(s.automated_check, eng) if s.automated_check else ("", _("Manual review"))
		line = have.get(s.name) or doc.append("lines", {"standard": s.name})
		line.auto_result, line.auto_basis = res or None, basis
	return doc


def _periodic(doc):
	reviews = frappe.get_all("GRC QA Review", filters={"review_type": ["like", "Engagement Review%"], "status": ["!=", "Draft"],
		"creation": ["between", [doc.period_from or "2000-01-01", doc.period_to or "2100-01-01"]]}, pluck="name")
	have = {l.standard: l for l in doc.lines}
	for s in frappe.get_all("GRC GIAS Standard", filters={"enabled": 1}, fields=["name", "level"], order_by="name"):
		line = have.get(s.name) or doc.append("lines", {"standard": s.name})
		if s.level != "Engagement":
			line.auto_basis = _("Function-level standard: assess manually with evidence")
			continue
		results = frappe.get_all("GRC QA Review Line", filters={"parent": ["in", reviews or [""]], "standard": s.name}, pluck="result")
		results = [r for r in results if r and r != NA]
		if not results:
			line.auto_result, line.auto_basis = None, _("No reviewed engagements in the period")
			continue
		conf = sum(1 for r in results if r == C)
		line.auto_result = C if conf == len(results) else (N if results.count(N) > len(results) / 2 else P)
		line.auto_basis = _("{0} of {1} engagement reviews conform").format(conf, len(results))
	return doc


def score(doc):
	vals = {C: 1, P: 0.5, N: 0}
	pts = []
	for l in doc.lines:
		r = l.result or l.auto_result
		if r in vals:
			pts.append(vals[r])
	doc.conformance_score = round(sum(pts) / len(pts) * 100, 1) if pts else 0
	doc.gaps = sum(1 for l in doc.lines if (l.result or l.auto_result) in (P, N))
	doc.generally_conforms = 1 if pts and doc.conformance_score >= 80 and not any((l.result or l.auto_result) == N for l in doc.lines) else 0


@frappe.whitelist()
def run_checks(review):
	doc = frappe.get_doc("GRC QA Review", review)
	doc.check_permission("write")
	run(doc)
	doc.save()
	return {"score": doc.conformance_score, "gaps": doc.gaps}


@frappe.whitelist()
def cae_approve(review):
	require(CAE_ROLES, _("approve QA conformance statements"))
	doc = frappe.get_doc("GRC QA Review", review)
	if doc.status != "Completed":
		frappe.throw(_("Mark the review Completed first."))
	doc.status = "CAE Approved"
	doc.cae_approved_by, doc.cae_approved_on = frappe.session.user, now_datetime()
	doc.save(ignore_permissions=True)
	if doc.engagement:
		frappe.db.set_value("GRC Audit Engagement", doc.engagement, "qa_score", doc.conformance_score, update_modified=False)
	return doc.status
