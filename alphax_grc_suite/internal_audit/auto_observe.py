# Copyright (c) 2026, Neotec Integrated Solutions
"""Draft observations raised automatically from test results.

A draft is raised once per source (procedure or analytic) when:
- a procedure is tested Effective with Exceptions or Ineffective,
- a design review concludes Inadequate, or
- an analytic linked to an engagement finds at least the minimum number of exceptions.

The draft is filled from the test data straight away, so it is useful without AI. When AI is set up, the
"finding_draft" skill then rewrites condition, criteria, cause, effect and recommendation in the background.
Every draft keeps is_draft_observation = 1, so it stays out of reports until an auditor confirms it.
"""

import json

import frappe
from frappe import _
from frappe.utils import cint, flt

from alphax_grc_suite.internal_audit import settings

SEV_BY_RESULT = {"Ineffective": "High", "Effective with Exceptions": "Medium"}
AI_FIELDS = ("condition", "criteria", "cause", "effect", "recommendation")
SEVERITIES = ("Critical", "High", "Medium", "Low", "Observation")
ROOT_CAUSES = ("People", "Process", "Technology", "Governance and Oversight", "Third Party", "External Event")


def enabled():
	return cint(frappe.db.get_single_value("GRC Settings", "ia_auto_draft"))


def _existing(source_doctype, source_name):
	return frappe.db.get_value("GRC Finding", {"source_doctype": source_doctype, "source_name": source_name}, "name")


def _control_text(control):
	if not control:
		return None
	c = frappe.db.get_value("GRC Control", control, ["name", "title", "description"], as_dict=True)
	if not c:
		return None
	return _("Control {0} ({1}) should operate as designed.").format(c.name, c.title) + (f" {frappe.utils.strip_html(c.description or '')[:400]}" if c.description else "")


def _severity_from_rate(rate):
	rate = flt(rate)
	return "High" if rate >= 10 else "Medium" if rate >= 2 else "Low"


# ---------------------------------------------------------------- triggers

def on_procedure_update(doc, method=None):
	if not enabled() or doc.finding or _existing("GRC Audit Procedure", doc.name):
		return
	before = doc.get_doc_before_save()
	result_hit = doc.result in SEV_BY_RESULT and (not before or before.result != doc.result)
	design_hit = doc.design_conclusion == "Inadequate" and (not before or before.design_conclusion != "Inadequate")
	if not (result_hit or design_hit):
		return
	if result_hit:
		cond = _("Testing of procedure {0} ({1}) concluded {2}.").format(doc.name, doc.title, _(doc.result))
		if cint(doc.exceptions):
			cond += " " + _("{0} exception(s) in a sample of {1}.").format(cint(doc.exceptions), cint(doc.sample_size) or "-")
		severity = SEV_BY_RESULT[doc.result]
	else:
		cond = _("The design review of procedure {0} ({1}) concluded the control is inadequately designed.").format(doc.name, doc.title)
		severity = "High"
	if doc.result_note:
		cond += "\n" + doc.result_note
	f = _make("GRC Audit Procedure", doc.name, title=doc.title, severity=severity, condition=cond, engagement=doc.engagement,
		procedure=doc.name, workpaper=doc.workpaper, control=doc.control, risk=doc.risk, requirement=doc.requirement,
		source_type="Audit")
	doc.db_set("finding", f.name, update_modified=False)


def after_analytic_run(doc):
	"""Called after an analytic runs (manually or on schedule)."""
	if not enabled() or not doc.engagement:
		return None
	if cint(doc.exception_count) < max(cint(settings.get("ia_auto_draft_min")), 1):
		return None
	existing = _existing("GRC Audit Analytic", doc.name)
	if existing:
		if frappe.db.get_value("GRC Finding", existing, "is_draft_observation"):
			frappe.get_doc("GRC Finding", existing).add_comment("Info", _("Re-run found {0} exception(s) ({1}%).").format(doc.exception_count, doc.exception_rate))
		return existing
	cond = _("Data analytic {0} ({1}, {2}) found {3} exception(s) in a population of {4} ({5}%).").format(
		doc.name, doc.title, _(doc.test_type), doc.exception_count, doc.population_count, doc.exception_rate)
	if doc.conformity:
		cond += " " + doc.conformity
	sample = _sample(doc.results_json)
	if sample:
		cond += "\n" + _("Examples: {0}").format(", ".join(sample))
	auditable_entity = doc.auditable_entity or frappe.db.get_value("GRC Audit Engagement", doc.engagement, "auditable_entity")
	f = _make("GRC Audit Analytic", doc.name, title=doc.title, severity=_severity_from_rate(doc.exception_rate), condition=cond,
		engagement=doc.engagement, procedure=doc.procedure, control=doc.control, auditable_entity=auditable_entity,
		source_type="Audit")
	if doc.procedure and not frappe.db.get_value("GRC Audit Procedure", doc.procedure, "finding"):
		frappe.db.set_value("GRC Audit Procedure", doc.procedure, "finding", f.name, update_modified=False)
	return f.name


def _sample(results_json, n=5):
	try:
		rows = (json.loads(results_json or "{}") or {}).get("exceptions") or []
	except Exception:
		return []
	return [str(r.get("name")) for r in rows[:n] if r.get("name")]


# ---------------------------------------------------------------- drafting

def _make(source_doctype, source_name, title, severity, condition, source_type, **links):
	links = {k: v for k, v in links.items() if v}
	f = frappe.get_doc({"doctype": "GRC Finding", "title": (title or _("Draft observation"))[:140], "severity": severity,
		"source_type": source_type, "source_doctype": source_doctype, "source_name": source_name, "is_draft_observation": 1,
		"status": "Open", "draft_origin": "Automatic", "condition": condition, "criteria": _control_text(links.get("control")),
		"recommendation": _("Confirm the exceptions with the process owner, find the cause, and agree corrective action."), **links})
	f.flags.ignore_permissions = True
	f.insert()
	frappe.db.set_value("GRC Finding", f.name, "modified", f.creation, update_modified=False)
	f.add_comment("Info", _("Draft observation raised automatically from {0} {1}. Confirm it with the auditee before it is reported.").format(_(source_doctype), source_name))
	if cint(frappe.db.get_single_value("GRC Settings", "ia_auto_draft_ai")) and _ai_ready():
		frappe.enqueue("alphax_grc_suite.internal_audit.auto_observe.ai_enrich", finding=f.name, queue="long", timeout=600,
			enqueue_after_commit=True, now=frappe.flags.in_test)
	return f


def _ai_ready():
	try:
		from alphax_grc_suite.ai import gateway

		return gateway.is_enabled() and cint(frappe.db.get_value("GRC AI Skill", "finding_draft", "enabled"))
	except Exception:
		return False


def ai_enrich(finding, force=False):
	"""Background: rewrite a draft with the finding_draft skill. Fields an auditor already changed are kept."""
	from alphax_grc_suite.ai import gateway
	from alphax_grc_suite.internal_audit import ai_api

	f = frappe.get_doc("GRC Finding", finding)
	if not cint(f.is_draft_observation) or f.source_doctype not in ("GRC Audit Procedure", "GRC Audit Analytic"):
		return None
	src = frappe.get_doc(f.source_doctype, f.source_name)
	if f.source_doctype == "GRC Audit Analytic":
		ctx = {"doc": ai_api._clean(src), "draft": ai_api._clean(f)}
		if src.procedure:
			ctx["procedure"] = ai_api._clean(frappe.get_doc("GRC Audit Procedure", src.procedure))
	else:
		ctx = {**ai_api.ctx_procedure(src, {}), "draft": ai_api._clean(f)}
	try:
		out = gateway.run_skill("finding_draft", ctx, reference=("GRC Finding", f.name), client=f.get("client"))
	except Exception:
		frappe.log_error(title=f"AI draft observation failed: {finding}")
		return None
	return apply_ai(f.name, out.get("data") or {}, out.get("invocation"), force=force)


def apply_ai(finding, data, invocation=None, force=False):
	f = frappe.get_doc("GRC Finding", finding)
	if not cint(f.is_draft_observation):
		return None
	# never overwrite a draft someone has edited since it was raised, unless they asked for a redraft
	touched = str(f.modified) != str(f.creation)
	if touched and not force:
		f.add_comment("Info", _("AI draft is ready in {0}; not applied because the observation has been edited.").format(invocation or "-"))
		return f.name
	for k in AI_FIELDS:
		if data.get(k):
			f.set(k, str(data[k]))
	if data.get("title"):
		f.title = str(data["title"])[:140]
	if data.get("severity") in SEVERITIES:
		f.severity = data["severity"]
	if data.get("root_cause_category") in ROOT_CAUSES:
		f.root_cause_category = data["root_cause_category"]
	if data.get("theme"):
		f.theme = str(data["theme"])[:140]
	f.draft_origin = "Automatic with AI"
	f.flags.ignore_permissions = True
	f.save()
	f.add_comment("Info", _("AI wrote this draft ({0}). Review every statement against the workpapers.").format(invocation or "-"))
	return f.name


@frappe.whitelist()
def redraft(finding):
	"""Ask AI again for a draft observation (button on the finding)."""
	f = frappe.get_doc("GRC Finding", finding)
	f.check_permission("write")
	if not cint(f.is_draft_observation):
		frappe.throw(_("Only draft observations can be redrafted."))
	if not _ai_ready():
		frappe.throw(_("AI is not set up, or the Draft observation skill is disabled."))
	return ai_enrich(f.name, force=True)


@frappe.whitelist()
def confirm(finding):
	"""Auditor confirms a draft: it becomes a reportable finding."""
	f = frappe.get_doc("GRC Finding", finding)
	f.check_permission("write")
	if not cint(f.is_draft_observation):
		return f.name
	missing = [frappe.get_meta("GRC Finding").get_label(k) for k in ("condition", "criteria", "effect", "recommendation") if not (f.get(k) or "").strip()]
	if missing:
		frappe.throw(_("Complete these before confirming: {0}").format(", ".join(missing)))
	f.is_draft_observation = 0
	f.save()
	f.add_comment("Info", _("Confirmed as a finding by {0}.").format(frappe.session.user))
	return f.name
