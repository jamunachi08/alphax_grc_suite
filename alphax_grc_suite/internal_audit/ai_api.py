# Copyright (c) 2026, Neotec Integrated Solutions
"""AI agents for the audit lifecycle. Each skill gets a context built from live records; output is a draft that an
auditor accepts, edits or rejects (the checkpoint is logged on the GRC AI Invocation)."""

import json

import frappe

from frappe.utils import strip_html

from alphax_grc_suite.ai import gateway

SKIP = {"owner", "modified_by", "creation", "modified", "docstatus", "idx", "lft", "rgt", "old_parent", "pack_snapshot", "history_html"}


def _clean(doc):
	d = doc.as_dict(no_default_fields=True) if hasattr(doc, "as_dict") else dict(doc)
	out = {}
	for k, v in d.items():
		if k in SKIP or k.startswith("_") or v in (None, "", 0, []):
			continue
		if isinstance(v, list):
			v = [{kk: vv for kk, vv in r.items() if kk not in SKIP and kk not in ("name", "parent", "parentfield", "parenttype", "doctype") and vv not in (None, "", 0)} for r in v]
		elif isinstance(v, str) and "<" in v and ">" in v:
			v = strip_html(v)
		out[k] = v
	return out


def _findings(filters, limit=40):
	return frappe.get_all("GRC Finding", filters=filters, fields=["name", "title", "severity", "status", "condition", "criteria", "cause",
		"effect", "recommendation", "theme", "root_cause_category", "repeat_finding", "management_response"], limit=limit, order_by="creation desc")


def _entity_ctx(name):
	if not name:
		return {}
	e = frappe.get_doc("GRC Auditable Entity", name)
	risks = [frappe.db.get_value("GRC Risk", r.risk, ["name", "title", "inherent_rating", "residual_rating", "status", "above_tolerance"], as_dict=True) for r in e.linked_risks]
	ctrls = [frappe.db.get_value("GRC Control", c.control, ["name", "title", "control_type", "frequency", "design_effectiveness",
		"operating_effectiveness", "last_tested_on", "last_check_status"], as_dict=True) for c in e.linked_controls]
	kris = frappe.get_all("GRC KRI", filters={"risk": ["in", [r.risk for r in e.linked_risks] or [""]]},
		fields=["name", "kri_name", "current_value", "current_status", "reading_overdue"], limit=20)
	return {"entity": _clean(e), "risks": [r for r in risks if r], "controls": [c for c in ctrls if c], "kris": kris,
		"findings": _findings({"auditable_entity": name}, 25),
		"engagements": frappe.get_all("GRC Audit Engagement", filters={"auditable_entity": name}, fields=["name", "title", "opinion", "end_date"], limit=10),
		"alerts": frappe.get_all("GRC Monitoring Alert", filters={"auditable_entity": name}, fields=["title", "classification", "raised_on"], limit=10)}


def ctx_entity(doc, extra):
	factors = frappe.get_all("GRC Audit Risk Factor", filters={"enabled": 1}, fields=["name", "category", "weight", "guide_1", "guide_3", "guide_5", "data_sources"])
	return {**_entity_ctx(doc.name), "factors": factors}


def ctx_plan(doc, extra):
	ents = frappe.get_all("GRC Auditable Entity", filters={"is_group": 0, "status": "Active"}, fields=["name", "entity_type", "residual_rating",
		"residual_score", "rating_confidence", "last_audited_on", "rotation_status", "open_findings", "repeat_findings", "rerate_required"], limit=300)
	return {"doc": _clean(doc), "universe": ents}


def ctx_engagement(doc, extra):
	return {"doc": _clean(doc), **_entity_ctx(doc.get("auditable_entity")),
		"procedures": frappe.get_all("GRC Audit Procedure", filters={"engagement": doc.name}, fields=["title", "procedure_type", "control", "status", "result"], limit=80)}


def ctx_procedure(doc, extra):
	ctl = frappe.get_doc("GRC Control", doc.control) if doc.control else None
	eng = frappe.get_doc("GRC Audit Engagement", doc.engagement)
	out = {"doc": _clean(doc), "control": _clean(ctl) if ctl else None, "engagement": {"title": eng.title, "objectives": eng.objectives,
		"scope": eng.scope, "criteria": eng.criteria}}
	if extra and extra.get("policy"):
		p = frappe.get_doc("GRC Policy", extra["policy"])
		p.check_permission("read")
		out["document"] = {"title": p.title, "content": strip_html(p.content or "")}
	if extra and extra.get("document_text"):
		out["document"] = {"title": extra.get("document_title") or "Supplied document", "content": extra["document_text"]}
	if doc.workpaper:
		out["workpaper"] = _clean(frappe.get_doc("GRC Audit Workpaper", doc.workpaper))
	return out


def ctx_workpaper(doc, extra):
	out = {"doc": _clean(doc)}
	if doc.procedure:
		out["procedure"] = _clean(frappe.get_doc("GRC Audit Procedure", doc.procedure))
	return out


def ctx_interview(doc, extra):
	eng = frappe.get_doc("GRC Audit Engagement", doc.engagement)
	open_p = frappe.get_all("GRC Audit Procedure", filters={"engagement": eng.name, "status": ["in", ["Not Started", "In Progress"]]},
		fields=["title", "objective", "design_conclusion", "result_note"], limit=40)
	return {"doc": _clean(doc), "engagement": {"title": eng.title, "scope": eng.scope, "objectives": eng.objectives, "risks": eng.engagement_risks},
		"open_procedures": open_p}


def ctx_report(doc, extra):
	from alphax_grc_suite.internal_audit.reporting import engagement_findings

	eng = frappe.get_doc("GRC Audit Engagement", doc.engagement)
	names = [r.finding for r in doc.findings] or engagement_findings(eng.name)
	return {"doc": _clean(doc), "engagement": _clean(eng), "findings": _findings({"name": ["in", names or [""]]}, 60)}


def ctx_finding_source(doc, extra):
	return ctx_procedure(doc, extra) if doc.doctype == "GRC Audit Procedure" else ctx_workpaper(doc, extra)


def ctx_action(doc, extra):
	out = {"doc": _clean(doc)}
	if doc.reference_doctype == "GRC Finding" and doc.reference_name:
		out["finding"] = _clean(frappe.get_doc("GRC Finding", doc.reference_name))
	files = frappe.get_all("File", filters={"attached_to_doctype": doc.doctype, "attached_to_name": doc.name}, pluck="file_name")
	out["attached_files"] = files + ([doc.evidence] if doc.evidence else [])
	return out


def ctx_alert(doc, extra):
	prior = _findings({"control": doc.control}, 15) if doc.control else []
	return {"doc": _clean(doc), "prior_findings_on_control": prior,
		"check": _clean(frappe.get_doc("GRC Check", doc.check)) if doc.check else None}


def ctx_meeting(doc, extra):
	prev = frappe.get_all("GRC Audit Committee Meeting", filters={"meeting_date": ["<", doc.meeting_date]}, fields=["name", "minutes", "pack_snapshot"],
		order_by="meeting_date desc", limit=2)
	return {"doc": _clean(doc), "snapshot": json.loads(doc.pack_snapshot or "{}"), "previous_meetings": [_clean(p) for p in prev]}


def ctx_qa(doc, extra):
	return {"doc": _clean(doc)}


def ctx_analytic(doc, extra):
	from alphax_grc_suite.internal_audit.analytics import doctype_fields

	return {"doc": {"question": doc.question, "source_doctype": doc.source_doctype, "test_type": doc.test_type}, "fields": doctype_fields(doc.source_doctype)}


def ctx_regchange(doc, extra):
	ctrls = frappe.get_all("GRC Control", fields=["name", "title", "domain", "mapped_frameworks"], limit=200)
	pols = frappe.get_all("GRC Policy", filters={"status": ["!=", "Retired"]}, fields=["name", "title", "document_type"], limit=100)
	fws = frappe.get_all("GRC Framework", fields=["name", "title"], limit=50)
	return {"doc": _clean(doc), "frameworks": fws, "controls": ctrls, "policies": pols}


def ctx_circular(doc, extra):
	"""Circular text (PDF or text attachment) for obligation intake, with the control catalogue to map against."""
	text = ""
	url = doc.get("circular_file") or (frappe.db.get_value("GRC Regulatory Change", doc.get("regulatory_change"), "attachment") if doc.get("regulatory_change") else None)
	if url:
		try:
			f = frappe.get_doc("File", {"file_url": url})
			content = f.get_content()
			if (url or "").lower().endswith(".pdf"):
				import io

				from pypdf import PdfReader

				text = "\n".join((p.extract_text() or "") for p in PdfReader(io.BytesIO(content)).pages[:60])
			else:
				text = content.decode("utf-8", "ignore") if isinstance(content, bytes) else str(content)
		except Exception:
			text = ""
	if not text and doc.get("regulatory_change"):
		text = frappe.db.get_value("GRC Regulatory Change", doc.regulatory_change, "summary") or ""
	ctrls = frappe.get_all("GRC Control", fields=["name", "title", "domain"], limit=300)
	return {"requirement": {"title": doc.get("title"), "regulator": doc.get("regulator"), "circular_ref": doc.get("circular_ref")},
		"circular_text": text[:40000], "impact_dimensions": [i.dimension for i in doc.get("impacts") or []], "controls": ctrls}


def ctx_generic(doc, extra):
	return {"doc": _clean(doc), "extra": extra or {}}


BUILDERS = {
	"entity_risk_rating": ctx_entity, "plan_proposal": ctx_plan, "engagement_setup": ctx_engagement, "scoping_memo": ctx_engagement,
	"engagement_letter": ctx_engagement, "evidence_request_list": ctx_engagement, "control_design_review": ctx_procedure,
	"test_procedure": ctx_procedure, "workpaper_qa": ctx_workpaper, "finding_draft": ctx_finding_source, "interview_questions": ctx_interview,
	"report_draft": ctx_report, "editorial_qa": ctx_report, "translate_ar": ctx_report, "theme_analysis": ctx_report,
	"closure_review": ctx_action, "alert_triage": ctx_alert, "committee_narrative": ctx_meeting, "committee_questions": ctx_meeting,
	"gias_commentary": ctx_qa, "analytic_filters": ctx_analytic, "regulatory_change_impact": ctx_regchange, "circular_obligations": ctx_circular,
}


@frappe.whitelist()
def run(skill, doctype, name, lang="en", extra=None):
	frappe.has_permission(doctype, "read", name, throw=True)
	doc = frappe.get_doc(doctype, name)
	extra = frappe.parse_json(extra) if isinstance(extra, str) else (extra or {})
	ctx = BUILDERS.get(skill, ctx_generic)(doc, extra)
	return gateway.run_skill(skill, ctx, reference=(doctype, name), client=doc.get("client"), lang=lang)


@frappe.whitelist()
def review(invocation, status, note=None):
	return gateway.mark_review(invocation, status, note)


@frappe.whitelist()
def enabled():
	return gateway.is_enabled()
