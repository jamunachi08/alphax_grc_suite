# Copyright (c) 2026, Neotec Integrated Solutions
"""Control / risk self-assessments and management surveys."""

import frappe
from frappe import _
from frappe.desk.form.assign_to import add as assign
from frappe.utils import flt, now_datetime

from alphax_grc_suite.internal_audit import IA_MANAGERS, has_any

VAL = {"Yes": 1.0, "Partially": 0.5, "No": 0.0}


def campaign_validate(doc):
	resp = frappe.get_all("GRC Self Assessment Response", filters={"campaign": doc.name, "status": ["!=", "Draft"]}, pluck="score_pct") if not doc.is_new() else []
	doc.responses_submitted = len(resp)
	doc.response_rate = round(len(resp) / len(doc.participants) * 100, 1) if doc.participants else 0
	doc.average_score = round(sum(flt(r) for r in resp) / len(resp), 1) if resp else 0


@frappe.whitelist()
def launch(campaign):
	doc = frappe.get_doc("GRC Self Assessment", campaign)
	doc.check_permission("write")
	if not doc.participants:
		frappe.throw(_("Add participants first."))
	tpl = frappe.get_doc("GRC Assessment Template", doc.template)
	sent = 0
	for p in doc.participants:
		if p.response:
			continue
		r = frappe.get_doc({"doctype": "GRC Self Assessment Response", "campaign": doc.name, "respondent": p.user,
			"auditable_entity": p.auditable_entity, "status": "Draft",
			"answers": [{"section": q.section, "question_code": q.question_code, "question": q.question_text, "weight": flt(q.weight) or 1,
				"expected_evidence": q.expected_evidence} for q in tpl.questions]})
		r.insert(ignore_permissions=True)
		frappe.share.add("GRC Self Assessment Response", r.name, p.user, read=1, write=1, notify=0)
		try:
			assign({"assign_to": [p.user], "doctype": r.doctype, "name": r.name, "date": doc.due_date,
				"description": _("Please complete: {0}").format(doc.title)})
		except Exception:
			pass
		p.response, p.participant_status = r.name, "Sent"
		sent += 1
	doc.status = "Launched"
	doc.launch_date = doc.launch_date or frappe.utils.today()
	doc.save()
	return sent


def response_validate(doc):
	if doc.status == "Draft":
		doc.score_pct = _score(doc)
		return
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if before and before.status == "Draft" and doc.status != "Draft":
		missing = [str(a.idx) for a in doc.answers if not a.answer]
		if missing:
			frappe.throw(_("Answer every question before submitting (rows {0}).").format(", ".join(missing[:20])))
		consent = frappe.db.get_value("GRC Self Assessment", doc.campaign, "consent_text")
		if consent and not doc.consent_given:
			frappe.throw(_("Confirm the declaration before submitting."))
		doc.submitted_on = now_datetime()
	if doc.status == "Reviewed" and before and before.status != "Reviewed":
		if not has_any(IA_MANAGERS | {"Internal Auditor"}):
			frappe.throw(_("Only internal audit can mark a response reviewed."))
		doc.reviewed_by = frappe.session.user
	doc.score_pct = _score(doc)


def _score(doc):
	num = den = 0
	for a in doc.answers:
		if a.answer in VAL:
			w = flt(a.weight) or 1
			num += w * VAL[a.answer]
			den += w
	return round(num / den * 100, 1) if den else 0


def response_on_update(doc):
	if doc.status == "Draft":
		return
	camp = frappe.get_doc("GRC Self Assessment", doc.campaign)
	for p in camp.participants:
		if p.response == doc.name:
			p.participant_status = "Reviewed" if doc.status == "Reviewed" else "Submitted"
	camp.flags.ignore_permissions = True
	camp.save()
	if doc.auditable_entity:
		frappe.db.set_value("GRC Auditable Entity", doc.auditable_entity, "self_assessment_score", doc.score_pct, update_modified=False)


def response_query(user=None):
	user = user or frappe.session.user
	if has_any(IA_MANAGERS | {"Internal Auditor", "GRC Analyst", "GRC Viewer"}):
		return ""
	return f"`tabGRC Self Assessment Response`.respondent = {frappe.db.escape(user)}"


def response_permission(doc, ptype=None, user=None):
	user = user or frappe.session.user
	if has_any(IA_MANAGERS | {"Internal Auditor", "GRC Analyst", "GRC Viewer"}):
		return True
	return doc.respondent == user
