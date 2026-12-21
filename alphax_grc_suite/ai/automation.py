# Copyright (c) 2026, Neotec Integrated Solutions
"""AI automations: AI that runs by itself when records change or on a schedule, inside guardrails, and learns from reviewers.

How it works
- An automation watches one record type (on create, on change of chosen fields, when a condition holds, or daily/weekly).
- It runs an AI skill with context about the record and its neighbours, plus the reviewers' past decisions.
- The result is a GRC AI Suggestion: field values, advice and proposed items, with confidence and reasons.
- A person accepts the fields they want, or rejects with a reason. In "Apply to empty fields when confident" mode, empty fields
  are filled automatically when confidence is high enough, and can be undone.

Guardrails
- a global switch and the agents' global pause; a monthly AI budget and a daily run cap across all automations
- a daily cap and a cooldown per automation; never runs while installing, migrating, importing or applying its own changes
- protected fields (status, approvals, ownership, workflow, child tables) can never be mapped or written
- values are checked against the field type (options, links, numbers, dates) before they are shown or applied
- an automation pauses itself if reviewers keep rejecting it, and tells the GRC managers why
"""

import json
from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, get_datetime, getdate, now_datetime, nowdate, strip_html

CACHE_KEY = "grc_ai_automation_map"
PROTECTED = {"name", "owner", "creation", "modified", "modified_by", "docstatus", "idx", "status", "workflow_state", "amended_from",
	"approved_by", "approved_on", "approver", "verified_by", "decided_by", "decided_on", "closed_on", "is_draft_observation",
	"cae_approved_by", "cae_approved_on", "signed_off_by", "rating_approved_by", "rating_approved_on", "company", "client"}
WRITABLE_TYPES = {"Data", "Small Text", "Text", "Long Text", "Text Editor", "Select", "Link", "Check", "Int", "Float", "Percent",
	"Currency", "Date"}
SKIP_DOCTYPES = {"GRC AI Suggestion", "GRC AI Automation", "GRC AI Invocation", "Version", "Comment", "Notification Log",
	"Error Log", "Activity Log", "Scheduled Job Log", "Communication", "ToDo"}
DECIDED = ("Accepted", "Partly Accepted", "Rejected", "Undone")


# ------------------------------------------------------------------ settings and guards

def _setting(key, default=None):
	try:
		v = frappe.db.get_single_value("GRC Settings", key)
	except Exception:
		return default
	return default if v is None else v


def globally_enabled():
	return cint(_setting("ai_automation_enabled", 1)) and not cint(_setting("agents_paused", 0))


def _budget_left():
	cap = flt(_setting("ai_automation_monthly_budget", 0))
	if not cap:
		return True
	start = getdate(nowdate()).replace(day=1)
	spent = frappe.db.sql("""select coalesce(sum(i.cost_estimate), 0) from `tabGRC AI Invocation` i
		where i.creation >= %s and exists (select 1 from `tabGRC AI Suggestion` s where s.invocation = i.name)""", start)[0][0]
	return flt(spent) < cap


def _all_paused():
	from alphax_grc_suite.ai import breaker
	from alphax_grc_suite.integrations import neotec_ai

	if neotec_ai.connected():
		return False
	names = frappe.get_all("GRC AI Provider", filters={"enabled": 1}, pluck="name")
	return bool(names) and all(breaker.paused(n) for n in names)


def _runs_today(automation=None):
	f = {"creation": [">=", nowdate()]}
	if automation:
		f["automation"] = automation
	return frappe.db.count("GRC AI Suggestion", f) + cint(frappe.cache.get_value(f"grc_ai_auto_empty:{automation or '*'}:{nowdate()}", expires=True) or 0)


def _bump_empty(automation):
	for k in (automation, "*"):
		key = f"grc_ai_auto_empty:{k}:{nowdate()}"
		try:
			frappe.cache.set_value(key, cint(frappe.cache.get_value(key, expires=True) or 0) + 1, expires_in_sec=90000)
		except Exception:
			pass


def can_run(a, ref_doctype=None, ref_name=None, dedupe_key=None, ignore_cooldown=False):
	"""Return None when the automation may run now, otherwise the reason it may not."""
	if not globally_enabled():
		return "AI automations are switched off or paused"
	if not cint(a.enabled) or cint(a.paused):
		return "automation disabled or paused"
	if not frappe.db.exists("GRC AI Skill", {"name": a.skill, "enabled": 1}):
		return "skill disabled"
	if not _budget_left():
		return "monthly AI budget reached"
	if _all_paused():
		return "AI providers paused after repeated failures"
	if _runs_today() >= cint(_setting("ai_automation_daily_cap", 500) or 500):
		return "daily cap for all automations reached"
	if _runs_today(a.name) >= (cint(a.max_runs_per_day) or 50):
		return "daily cap for this automation reached"
	if ref_name and not ignore_cooldown:
		f = {"automation": a.name}
		if dedupe_key:
			f["dedupe_key"] = dedupe_key
		else:
			f.update({"reference_doctype": ref_doctype, "reference_name": ref_name})
		hours = cint(a.cooldown_hours)
		if hours:
			f["creation"] = [">=", now_datetime() - timedelta(hours=hours)]
		if frappe.db.exists("GRC AI Suggestion", f) or frappe.db.exists("GRC AI Suggestion", {**{k: v for k, v in f.items() if k != "creation"}, "status": "Pending"}):
			return "already suggested for this record recently"
	return None


# ------------------------------------------------------------------ event triggers

def _event_map():
	m = frappe.cache.get_value(CACHE_KEY)
	if m is None:
		m = {}
		for r in frappe.get_all("GRC AI Automation", filters={"enabled": 1, "paused": 0, "trigger": ["in", ["On Create", "On Change", "On Create or Change"]]},
			fields=["name", "reference_doctype"]):
			if r.reference_doctype:
				m.setdefault(r.reference_doctype, []).append(r.name)
		frappe.cache.set_value(CACHE_KEY, m)
	return m


def clear_cache(*args, **kwargs):
	frappe.cache.delete_value(CACHE_KEY)


def on_doc_event(doc, method=None):
	"""doc_events['*'] hook. Cheap when nothing watches the record type."""
	if doc.doctype in SKIP_DOCTYPES or frappe.flags.grc_ai_applying:
		return
	f = frappe.flags
	if f.in_install or f.in_migrate or f.in_import or f.in_patch or f.in_setup_wizard or f.in_uninstall:
		return
	try:
		names = _event_map().get(doc.doctype)
	except Exception:
		return
	if not names:
		return
	is_new = bool(doc.flags.in_insert) or method == "after_insert"
	for name in names:
		try:
			a = frappe.get_cached_doc("GRC AI Automation", name)
			if method == "after_insert" and a.trigger not in ("On Create", "On Create or Change"):
				continue
			if method == "on_update":
				if is_new or a.trigger not in ("On Change", "On Create or Change"):
					continue
				if not _changed(doc, a.watch_fields):
					continue
			if not _condition(a, doc):
				continue
			dk = _dedupe(a, doc)
			if can_run(a, doc.doctype, doc.name, dk):
				continue
			frappe.enqueue("alphax_grc_suite.ai.automation.run", automation=a.name, doctype=doc.doctype, name=doc.name,
				queue="long", timeout=600, enqueue_after_commit=True, now=bool(frappe.flags.in_test))
		except Exception:
			frappe.log_error(title=f"AI automation trigger failed: {name}")


def _changed(doc, watch):
	before = doc.get_doc_before_save()
	if not before:
		return False
	fields = [x.strip() for x in (watch or "").split(",") if x.strip()]
	if not fields:
		return True
	return any(str(before.get(x) or "") != str(doc.get(x) or "") for x in fields)


def _condition(a, doc):
	if not (a.condition or "").strip():
		return True
	try:
		return bool(frappe.safe_eval(a.condition, None, {"doc": doc, "today": nowdate(), "getdate": getdate}))
	except Exception:
		frappe.log_error(title=f"AI automation condition failed: {a.name}")
		return False


def _dedupe(a, doc):
	return f"{a.dedupe_field}={doc.get(a.dedupe_field)}" if a.dedupe_field and doc and doc.get(a.dedupe_field) else None


# ------------------------------------------------------------------ scheduled triggers

def _filters(text):
	if not (text or "").strip():
		return {}
	raw = json.loads(text)

	def fix(v):
		if isinstance(v, str) and v.startswith("$today"):
			return add_days(nowdate(), cint(v[6:] or 0))
		if isinstance(v, list):
			return [fix(x) for x in v]
		return v
	if isinstance(raw, dict):
		return {k: fix(v) for k, v in raw.items()}
	return [fix(x) for x in raw]


def scheduled(trigger):
	for name in frappe.get_all("GRC AI Automation", filters={"enabled": 1, "paused": 0, "trigger": trigger}, pluck="name"):
		a = frappe.get_doc("GRC AI Automation", name)
		try:
			if not a.reference_doctype:
				if not can_run(a):
					run(a.name)
				continue
			flt_ = _filters(a.schedule_filters)
			for rec in frappe.get_all(a.reference_doctype, filters=flt_, pluck="name", limit=(cint(a.max_runs_per_day) or 50) * 3,
				order_by=_urgent_first(a.reference_doctype, flt_)):
				doc = frappe.get_doc(a.reference_doctype, rec)
				if not _condition(a, doc):
					continue
				reason = can_run(a, doc.doctype, doc.name, _dedupe(a, doc))
				if reason:
					if "cap" in reason or "budget" in reason or "paused" in reason:
						break
					continue
				run(a.name, doc.doctype, doc.name)
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"Scheduled AI automation failed: {name}")


def _urgent_first(doctype, filters):
	"""Most urgent first: by the first date field in the filters, else the oldest-changed record."""
	meta = frappe.get_meta(doctype)
	keys = filters.keys() if isinstance(filters, dict) else [f[1] if len(f) == 4 else f[0] for f in filters if isinstance(f, (list, tuple))]
	for k in keys:
		df = meta.get_field(k)
		if df and df.fieldtype in ("Date", "Datetime"):
			return f"`{k}` asc"
	return "modified asc"


def daily():
	scheduled("Daily")


def weekly():
	scheduled("Weekly")


# ------------------------------------------------------------------ context

def _clean(doc, limit=6000):
	if not doc:
		return None
	d = doc.as_dict(no_default_fields=True) if hasattr(doc, "as_dict") else dict(doc)
	out = {}
	for k, v in d.items():
		if k in ("doctype", "name") or v in (None, "", [], 0) and k not in ("name",):
			continue
		if isinstance(v, str):
			v = strip_html(v)[:limit]
		if isinstance(v, list):
			v = [{kk: vv for kk, vv in (r.items() if isinstance(r, dict) else {}) if kk not in ("name", "parent", "parenttype", "parentfield", "doctype", "idx")
				and vv not in (None, "", 0)} for r in v[:40]]
		out[k] = v
	out["record"] = f"{doc.doctype} {doc.name}" if hasattr(doc, "doctype") else None
	return out


def _options(doctype, fields):
	meta = frappe.get_meta(doctype)
	out = {}
	for f in fields:
		df = meta.get_field(f)
		if not df:
			continue
		if df.fieldtype == "Select":
			out[f] = [o for o in (df.options or "").split("\n") if o]
		elif df.fieldtype == "Link" and df.options and frappe.db.count(df.options) <= 60:
			out[f] = frappe.get_all(df.options, pluck="name", limit=60)
		elif df.fieldtype == "Check":
			out[f] = [0, 1]
	return out


def _titles(doctype, filters, fields, limit=10, order_by="modified desc"):
	try:
		return frappe.get_all(doctype, filters=filters, fields=fields, limit=limit, order_by=order_by)
	except Exception:
		return []


def build_context(a, doc):
	ctx = {"record": _clean(doc) if doc else None, "today": nowdate()}
	if doc and a.mappings:
		ctx["allowed_values"] = _options(doc.doctype, [m.target_field for m in a.mappings])
	b = a.context_builder or "Generic"
	if b == "Incident":
		ctx["similar_incidents"] = _titles("GRC Incident", {"incident_type": doc.incident_type, "name": ["!=", doc.name]},
			["name", "title", "severity", "root_cause", "lessons_learned"], 8)
		ctx["rules"] = ("PDPL: a personal data breach is notified to SDAIA within 72 hours of becoming aware of it, and affected people "
			"without undue delay where it may harm them. NCA ECC: cybersecurity incidents affecting national critical systems are reported to NCA.")
	elif b == "Risk":
		ctx["categories"] = frappe.get_all("GRC Risk Category", pluck="name", limit=60)
		ctx["likelihood_levels"] = _titles("GRC Likelihood Level", {}, ["name", "level", "frequency_hint"], 10, "level asc")
		ctx["impact_levels"] = _titles("GRC Impact Level", {}, ["name", "level"], 10, "level asc")
		ctx["possible_duplicates"] = _titles("GRC Risk", {"name": ["!=", doc.name], "status": ["!=", "Closed"]}, ["name", "title", "category"], 40)
	elif b == "Action Closure":
		if doc.reference_doctype and doc.reference_name and frappe.db.exists(doc.reference_doctype, doc.reference_name):
			ctx["source"] = _clean(frappe.get_doc(doc.reference_doctype, doc.reference_name), 3000)
		ctx["attachments"] = frappe.get_all("File", filters={"attached_to_doctype": doc.doctype, "attached_to_name": doc.name}, pluck="file_name")
		ctx["comments"] = [strip_html(c)[:500] for c in frappe.get_all("Comment", filters={"reference_doctype": doc.doctype,
			"reference_name": doc.name, "comment_type": "Comment"}, pluck="content", limit=10)]
	elif b == "Monitoring Alert":
		ctx["prior_alerts"] = _titles("GRC Monitoring Alert", {"name": ["!=", doc.name], "check": doc.get("check"), "analytic": doc.get("analytic")},
			["name", "title", "classification", "decision", "existing_finding"], 8)
		ctx["open_findings_on_control"] = _titles("GRC Finding", {"control": doc.control, "status": ["not in", ["Closed", "Cancelled"]]},
			["name", "title", "severity"], 8) if doc.control else []
	elif b == "Vendor Assessment":
		if doc.third_party:
			ctx["third_party"] = _clean(frappe.get_doc("GRC Third Party", doc.third_party), 2000)
	elif b == "Data Subject Request":
		ctx["processing_activities"] = _titles("GRC Processing Activity", {}, ["name", "activity_name"] if frappe.get_meta("GRC Processing Activity").has_field("activity_name") else ["name"], 40)
		ctx["rules"] = "PDPL: respond to a data subject request within 30 days; extension only where the law allows, with notice to the requester. Verify identity first."
	elif b == "Third Party":
		ctx["rules"] = ("Saudi context: SAMA CSF expects cloud services hosted in the Kingdom unless approved; PDPL requires a data processing "
			"agreement when a processor handles personal data; critical suppliers need a right-to-audit clause.")
	elif b == "Exception":
		for fld, dt in (("check", "GRC Check"), ("control", "GRC Control"), ("compensating_control", "GRC Control"), ("finding", "GRC Finding")):
			if doc.get(fld) and frappe.db.exists(dt, doc.get(fld)):
				ctx[fld] = _clean(frappe.get_doc(dt, doc.get(fld)), 1500)
		ctx["prior_exceptions"] = _titles("GRC Exception", {"name": ["!=", doc.name], "check": doc.get("check")},
			["name", "title", "status", "exception_type", "valid_until"], 8) if doc.get("check") else []
	elif b == "Policy Review":
		ctx["record"]["content"] = strip_html(doc.content or "")[:8000]
		ctx["regulatory_changes_last_year"] = _titles("GRC Regulatory Change", {"creation": [">=", add_days(nowdate(), -365)]},
			["name", "title"], 20) if frappe.db.exists("DocType", "GRC Regulatory Change") else []
	elif b == "Check Failure":
		if doc.check:
			ctx["check"] = _clean(frappe.get_doc("GRC Check", doc.check), 2000)
			ctx["recent_runs"] = _titles("GRC Check Run", {"check": doc.check}, ["name", "run_on", "status", "violations", "message"], 6)
	elif b == "Finding Action Plan":
		ctx["existing_actions"] = _titles("GRC Action", {"reference_doctype": "GRC Finding", "reference_name": doc.name}, ["title", "status", "due_date"], 10)
		similar = _titles("GRC Finding", {"name": ["!=", doc.name], "status": "Closed", "theme": doc.theme} if doc.theme else
			{"name": ["!=", doc.name], "status": "Closed", "control": doc.control or "-"}, ["name", "title"], 5)
		ctx["what_worked_before"] = [{"finding": s.title, "actions": _titles("GRC Action", {"reference_doctype": "GRC Finding",
			"reference_name": s.name, "status": "Closed"}, ["title", "description"], 4)} for s in similar]
	elif b == "Digest":
		ctx["metrics"] = digest_metrics()
	if cint(a.learn_from_feedback):
		ctx["feedback_from_reviewers"] = feedback(a)
	return ctx


def feedback(a):
	"""What reviewers accepted and rejected recently: the automation learns from it through the prompt."""
	n = cint(a.examples) or 3
	acc = frappe.get_all("GRC AI Suggestion", filters={"automation": a.name, "status": ["in", ["Accepted", "Partly Accepted"]]},
		fields=["name", "title"], order_by="decided_on desc", limit=n)
	out = {"accepted": [], "rejected": []}
	for s in acc:
		kept = frappe.get_all("GRC AI Suggestion Field", filters={"parent": s.name, "applied": 1}, fields=["fieldname", "suggested_value"])
		out["accepted"].append({"record": s.title, "values_kept": {k.fieldname: k.suggested_value for k in kept}})
	for s in frappe.get_all("GRC AI Suggestion", filters={"automation": a.name, "status": ["in", ["Rejected", "Undone"]]},
		fields=["title", "summary", "reject_reason"], order_by="decided_on desc", limit=n):
		out["rejected"].append({"record": s.title, "suggested": (s.summary or "")[:300], "reviewer_reason": s.reject_reason or ""})
	return out if (out["accepted"] or out["rejected"]) else None


def digest_metrics():
	today = nowdate()
	q = lambda dt, f: frappe.db.count(dt, f) if frappe.db.exists("DocType", dt) else 0
	return {
		"risks_above_appetite": q("GRC Risk", {"within_appetite": 0, "status": ["!=", "Closed"], "residual_score": [">", 0]}),
		"risks_review_overdue": q("GRC Risk", {"next_review_date": ["<", today], "status": ["!=", "Closed"]}),
		"open_incidents": q("GRC Incident", {"status": ["not in", ["Closed", "Recovered"]]}),
		"incidents_notification_overdue": q("GRC Incident", {"deadline_breached": 1, "status": ["!=", "Closed"]}),
		"overdue_actions": q("GRC Action", {"is_overdue": 1, "status": ["in", ["Open", "In Progress"]]}),
		"open_findings_critical_high": q("GRC Finding", {"severity": ["in", ["Critical", "High"]], "status": ["not in", ["Closed", "Cancelled", "Risk Accepted"]], "is_draft_observation": 0}),
		"dsr_overdue": q("GRC Data Subject Request", {"is_overdue": 1, "status": ["not in", ["Completed", "Rejected"]]}),
		"evidence_expiring_30d": q("GRC Evidence", {"valid_until": ["between", [today, add_days(today, 30)]]}),
		"vendor_assessments_due": q("GRC Third Party", {"next_assessment_due": ["<", today], "status": "Active"}),
		"policies_review_due": q("GRC Policy", {"next_review_date": ["<", add_days(today, 30)], "status": "Published"}),
		"monitoring_alerts_new": q("GRC Monitoring Alert", {"status": "New"}),
		"ai_suggestions_pending": q("GRC AI Suggestion", {"status": "Pending"}),
		"top_overdue_actions": _titles("GRC Action", {"is_overdue": 1, "status": ["in", ["Open", "In Progress"]]}, ["name", "title", "action_owner", "due_date"], 5, "due_date asc"),
	}


# ------------------------------------------------------------------ running

def _coerce(meta, field, value):
	"""Return the value in the field's type, or raise ValueError."""
	df = meta.get_field(field)
	if not df:
		raise ValueError("no such field")
	if value is None or value == "":
		raise ValueError("empty")
	t = df.fieldtype
	if t == "Check":
		if isinstance(value, str):
			return 1 if value.strip().lower() in ("1", "true", "yes", "y") else 0
		return 1 if value else 0
	if t in ("Int",):
		return cint(value)
	if t in ("Float", "Percent", "Currency"):
		return flt(value)
	if t == "Date":
		return str(getdate(value))
	if t == "Select":
		opts = [o for o in (df.options or "").split("\n") if o]
		match = next((o for o in opts if o.lower() == str(value).strip().lower()), None)
		if not match:
			raise ValueError(f"not one of {opts}")
		return match
	if t == "Link":
		v = str(value).strip()
		if not frappe.db.exists(df.options, v):
			hit = frappe.db.get_value(df.options, {"title": v}, "name") if frappe.get_meta(df.options).has_field("title") else None
			if not hit:
				raise ValueError(f"no {df.options} named {v}")
			v = hit
		return v
	if isinstance(value, (list, dict)):
		value = "\n".join(f"- {x}" for x in value) if isinstance(value, list) else json.dumps(value, ensure_ascii=False)
	v = str(value)
	return v[: df.length or 140] if t == "Data" else v


def _is_empty(doc, field, meta):
	v = doc.get(field)
	df = meta.get_field(field)
	if v in (None, "", 0, 0.0):
		return True
	return bool(df and df.default and str(v) == str(df.default))


@frappe.whitelist()
def run(automation, doctype=None, name=None, force=False):
	"""Run one automation now on one record (or with no record for digests). Returns the suggestion name or None."""
	a = frappe.get_doc("GRC AI Automation", automation)
	if force:
		a.check_permission("write")
	doc = frappe.get_doc(doctype, name) if doctype and name else None
	reason = can_run(a, doctype, name, _dedupe(a, doc), ignore_cooldown=bool(force))
	if reason:
		if force:
			frappe.throw(_("Not run: {0}").format(_(reason)))
		return None
	from alphax_grc_suite.ai import gateway

	if not gateway.is_enabled():
		return None
	ctx = build_context(a, doc)
	lang = "ar" if (frappe.local.lang or "").startswith("ar") else "en"
	try:
		out = gateway.run_skill(a.skill, ctx, reference=(doctype, name) if doc else None, client=doc.get("client") if doc else None, lang=lang)
	except Exception:
		frappe.log_error(title=f"AI automation run failed: {a.name}")
		_stat(a.name, runs=1)
		return None
	data = out.get("data") or {}
	if out.get("injection"):
		data["_injection"] = out["injection"]
	cost = flt(frappe.db.get_value("GRC AI Invocation", out.get("invocation"), "cost_estimate"))
	s = _suggestion(a, doc, data, out.get("invocation"), ctx)
	_stat(a.name, runs=1, cost=cost, suggestions=1 if s else 0)
	if not s:
		_bump_empty(a.name)
		return None
	_notify(a, doc, s)
	if a.handler == "Send Digest":
		send_digest(s)
	return s.name


def _suggestion(a, doc, data, invocation, ctx=None):
	meta = frappe.get_meta(doc.doctype) if doc else None
	conf = data.get("confidence")
	conf = None if conf in (None, "") else max(0, min(100, flt(conf) * (100 if flt(conf) <= 1 and isinstance(conf, float) else 1)))
	injection = data.get("_injection") or []
	if injection and conf is not None:
		conf = min(conf, 50)  # a record that tries to instruct the model never earns an automatic change
	rows = []
	if doc and a.apply_mode != "Advice only":
		for m in a.mappings:
			if m.output_key not in data or m.target_field in PROTECTED:
				continue
			try:
				val = _coerce(meta, m.target_field, data[m.output_key])
			except ValueError:
				continue
			if str(doc.get(m.target_field) or "") == str(val):
				continue
			df = meta.get_field(m.target_field)
			rows.append({"fieldname": m.target_field, "label": _(df.label), "current_value": "" if doc.get(m.target_field) is None else str(doc.get(m.target_field)),
				"suggested_value": str(val)})
	advice = data.get("advice_html") or data.get("advice") or ""
	items = data.get("items") or []
	if not rows and not advice and not items:
		return None
	# a newer suggestion replaces any pending one for the same record
	if doc:
		for old in frappe.get_all("GRC AI Suggestion", filters={"automation": a.name, "reference_doctype": doc.doctype, "reference_name": doc.name,
			"status": "Pending"}, pluck="name"):
			frappe.db.set_value("GRC AI Suggestion", old, "status", "Superseded")
	assignee = doc.get(a.notify_field) if doc and a.notify_field and frappe.db.exists("User", doc.get(a.notify_field) or "") else None
	label = (doc.get(meta.title_field) if meta.title_field else None) or (doc.get(a.dedupe_field) if a.dedupe_field else None) or doc.name if doc else None
	s = frappe.get_doc({"doctype": "GRC AI Suggestion", "title": f"{a.title}: {label}"[:140] if doc else f"{a.title} {nowdate()}",
		"automation": a.name, "status": "Pending", "confidence": conf, "reference_doctype": doc.doctype if doc else None,
		"reference_name": doc.name if doc else None, "dedupe_key": _dedupe(a, doc), "assigned_to": assignee, "urgent": 1 if data.get("urgent") else 0,
		"injection_suspected": 1 if injection else 0, "injection_notes": "; ".join(injection) or None,
		"summary": (data.get("summary") or "")[:2000], "rationale": (data.get("rationale") or "")[:2000],
		"advice": frappe.utils.sanitize_html(advice) if advice else None, "items_json": json.dumps(items, ensure_ascii=False, indent=1) if items else None,
		"invocation": invocation, "fields": rows, "context_json": _ctx_json(ctx)})
	s.flags.ignore_permissions = True
	s.insert()
	if doc and rows and not injection and a.apply_mode == "Apply to empty fields when confident" and conf is not None and conf >= flt(a.min_confidence or 80):
		empty = [r.fieldname for r in s.fields if _is_empty(doc, r.fieldname, meta)]
		if empty:
			_apply(s, empty, auto=True)
	return s


def _ctx_json(ctx):
	if not ctx:
		return None
	from alphax_grc_suite.ai.fit import fit

	return fit({k: v for k, v in ctx.items() if k != "feedback_from_reviewers"}, 20000)


def _apply(s, fields, auto=False):
	doc = frappe.get_doc(s.reference_doctype, s.reference_name)
	if not auto:
		doc.check_permission("write")
	meta = frappe.get_meta(doc.doctype)
	changed = []
	for r in s.fields:
		if r.fieldname not in fields or cint(r.applied) or r.fieldname in PROTECTED:
			continue
		try:
			val = _coerce(meta, r.fieldname, r.suggested_value)
		except ValueError:
			continue
		r.previous_value = "" if doc.get(r.fieldname) is None else str(doc.get(r.fieldname))
		doc.set(r.fieldname, val)
		r.applied = 1
		changed.append(r.label or r.fieldname)
	if not changed:
		return []
	frappe.flags.grc_ai_applying = True
	try:
		doc.flags.ignore_permissions = auto
		doc.save()
	finally:
		frappe.flags.grc_ai_applying = False
	doc.add_comment("Info", _("AI automation {0} {1}: {2} ({3})").format(s.automation, _("filled") if auto else _("applied"), ", ".join(changed), s.name))
	if auto:
		s.status = "Applied Automatically" if all(cint(r.applied) for r in s.fields) else "Pending"
		_stat(s.automation, auto_applied=1)
	s.flags.ignore_permissions = True
	s.save()
	return changed


def _notify(a, doc, s):
	users = set()
	if s.assigned_to:
		users.add(s.assigned_to)
	if a.notify_role:
		users |= set(frappe.get_all("Has Role", filters={"role": a.notify_role, "parenttype": "User"}, pluck="parent"))
	users = {u for u in users if u not in ("Administrator", "Guest") and frappe.db.get_value("User", u, "enabled")}
	subject = (_("Urgent: ") if s.urgent else "") + _("AI suggestion: {0}").format(s.title)
	for u in list(users)[:20]:
		frappe.get_doc({"doctype": "Notification Log", "for_user": u, "type": "Alert", "document_type": "GRC AI Suggestion",
			"document_name": s.name, "subject": subject[:140], "email_content": s.summary}).insert(ignore_permissions=True)


# ------------------------------------------------------------------ decisions

@frappe.whitelist()
def pending_for(doctype, name):
	if not frappe.has_permission(doctype, "read", name):
		return []
	out = []
	for s in frappe.get_all("GRC AI Suggestion", filters={"reference_doctype": doctype, "reference_name": name,
		"status": ["in", ["Pending", "Applied Automatically"]]}, pluck="name", order_by="creation desc", limit=5):
		out.append(suggestion_view(s))
	return out


@frappe.whitelist()
def suggestion_view(name):
	s = frappe.get_doc("GRC AI Suggestion", name)
	if s.reference_doctype and s.reference_name:
		frappe.has_permission(s.reference_doctype, "read", s.reference_name, throw=True)
	else:
		s.check_permission("read")
	a = frappe.db.get_value("GRC AI Automation", s.automation, ["title", "title_ar", "handler"], as_dict=True) or {}
	return {"name": s.name, "title": s.title, "status": s.status, "automation": s.automation, "automation_title": a.get("title"),
		"automation_title_ar": a.get("title_ar"), "handler": a.get("handler"), "confidence": s.confidence, "summary": s.summary,
		"rationale": s.rationale, "advice": s.advice, "urgent": s.urgent, "items": json.loads(s.items_json) if s.items_json else [],
		"reference_doctype": s.reference_doctype, "reference_name": s.reference_name, "creation": str(s.creation),
		"injection_suspected": s.injection_suspected, "injection_notes": s.injection_notes,
		"fields": [{"fieldname": r.fieldname, "label": r.label, "current": r.current_value, "suggested": r.suggested_value, "applied": cint(r.applied)} for r in s.fields]}


@frappe.whitelist()
def decide(suggestion, accept=None, items=None, reason=None):
	"""accept: list of field names to apply ([] rejects the fields); items: indexes of proposed items to create."""
	s = frappe.get_doc("GRC AI Suggestion", suggestion)
	if s.status not in ("Pending", "Applied Automatically"):
		frappe.throw(_("This suggestion is already {0}.").format(_(s.status)))
	if s.reference_doctype and s.reference_name:
		frappe.has_permission(s.reference_doctype, "write", s.reference_name, throw=True)
	else:
		s.check_permission("write")
	accept = frappe.parse_json(accept) if isinstance(accept, str) else (accept or [])
	items = frappe.parse_json(items) if isinstance(items, str) else (items or [])
	applied = _apply(s, accept) if accept and s.reference_name else []
	s.reload()
	created = []
	handler = frappe.db.get_value("GRC AI Automation", s.automation, "handler")
	if items and handler == "Create Actions":
		created = create_actions(s, [cint(i) for i in items])
	offered = len(s.fields) + len(json.loads(s.items_json or "[]"))
	took = sum(1 for r in s.fields if cint(r.applied)) + len(created)
	if took == 0:
		if not (reason or "").strip() and offered:
			frappe.throw(_("Give a reason for rejecting, so the automation can learn from it."))
		status = "Rejected"
	elif took >= offered:
		status = "Accepted"
	else:
		status = "Partly Accepted"
	s.update({"status": status, "decided_by": frappe.session.user, "decided_on": now_datetime(), "reject_reason": (reason or "")[:1000] or None,
		"created_records": ", ".join(created) or None})
	s.flags.ignore_permissions = True
	s.save()
	_stat(s.automation, **{{"Accepted": "accepted", "Partly Accepted": "partly_accepted", "Rejected": "rejected"}[status]: 1})
	_review_invocation(s, status)
	_learn(s.automation)
	_collect(s, status)
	return {"status": status, "applied": applied, "created": created}


@frappe.whitelist()
def undo(suggestion, reason=None):
	"""Put back values the automation filled, where nobody has changed them since."""
	s = frappe.get_doc("GRC AI Suggestion", suggestion)
	doc = frappe.get_doc(s.reference_doctype, s.reference_name)
	doc.check_permission("write")
	meta = frappe.get_meta(doc.doctype)
	restored = []
	for r in s.fields:
		if not cint(r.applied):
			continue
		try:
			same = str(doc.get(r.fieldname) if doc.get(r.fieldname) is not None else "") == str(_coerce(meta, r.fieldname, r.suggested_value))
		except ValueError:
			same = False
		if same:
			doc.set(r.fieldname, None if r.previous_value in (None, "") else _coerce(meta, r.fieldname, r.previous_value))
			r.applied = 0
			restored.append(r.label or r.fieldname)
	if restored:
		frappe.flags.grc_ai_applying = True
		try:
			doc.save()
		finally:
			frappe.flags.grc_ai_applying = False
		doc.add_comment("Info", _("AI changes undone: {0} ({1})").format(", ".join(restored), s.name))
	s.update({"status": "Undone", "decided_by": frappe.session.user, "decided_on": now_datetime(), "reject_reason": (reason or _("Undone"))[:1000]})
	s.flags.ignore_permissions = True
	s.save()
	_stat(s.automation, rejected=1)
	_review_invocation(s, "Rejected")
	_learn(s.automation)
	_collect(s, "Undone")
	return restored


def _collect(s, status):
	try:
		from alphax_grc_suite.ai import evals

		evals.collect(s, status)
	except Exception:
		frappe.log_error(title=f"Could not add a test case from {s.name}")


def _review_invocation(s, status):
	if not s.invocation:
		return
	m = {"Accepted": "Accepted", "Partly Accepted": "Edited and Accepted", "Rejected": "Rejected"}
	frappe.db.set_value("GRC AI Invocation", s.invocation, {"review_status": m.get(status, "Rejected"), "reviewed_by": frappe.session.user,
		"reviewed_on": now_datetime(), "review_note": (s.reject_reason or "")[:500]}, update_modified=False)


def create_actions(s, indexes):
	"""Handler: create remediation actions from the accepted proposed items, owned by the finding owner."""
	if s.reference_doctype != "GRC Finding":
		return []
	f = frappe.get_doc("GRC Finding", s.reference_name)
	items = json.loads(s.items_json or "[]")
	made = []
	prio = {"Critical": "Critical", "High": "High", "Medium": "Medium", "Low": "Low"}
	for i in indexes:
		if i < 0 or i >= len(items):
			continue
		it = items[i] if isinstance(items[i], dict) else {"title": str(items[i])}
		days = cint(it.get("due_in_days")) or {"Critical": 14, "High": 30, "Medium": 60}.get(f.severity, 90)
		a = frappe.get_doc({"doctype": "GRC Action", "title": str(it.get("title") or _("Action"))[:140], "reference_doctype": "GRC Finding",
			"reference_name": f.name, "action_type": "Corrective", "status": "Open", "priority": prio.get(it.get("priority"), prio.get(f.severity, "Medium")),
			"action_owner": f.finding_owner or frappe.session.user, "due_date": add_days(nowdate(), days),
			"description": str(it.get("description") or "")[:2000], "client": f.get("client")})
		a.insert()
		made.append(a.name)
	if made:
		f.add_comment("Info", _("Actions created from AI suggestion {0}: {1}").format(s.name, ", ".join(made)))
	return made


def send_digest(s):
	users = set(frappe.get_all("Has Role", filters={"role": "GRC Manager", "parenttype": "User"}, pluck="parent"))
	users = [u for u in users if u not in ("Administrator", "Guest") and frappe.db.get_value("User", u, "enabled")]
	for u in users[:50]:
		frappe.get_doc({"doctype": "Notification Log", "for_user": u, "type": "Alert", "document_type": "GRC AI Suggestion",
			"document_name": s.name, "subject": _("Weekly GRC briefing")[:140], "email_content": s.advice or s.summary}).insert(ignore_permissions=True)
	if users and not frappe.flags.in_test:
		frappe.sendmail(recipients=users, subject=_("Weekly GRC briefing"), message=(s.advice or s.summary or ""),
			reference_doctype="GRC AI Suggestion", reference_name=s.name, delayed=True)


# ------------------------------------------------------------------ statistics and learning

def _stat(automation, **inc):
	fields = ("runs", "suggestions", "accepted", "partly_accepted", "rejected", "auto_applied", "cost_total")
	cur = frappe.db.get_value("GRC AI Automation", automation, list(fields), as_dict=True)
	if not cur:
		return
	upd = {}
	for k, v in inc.items():
		key = "cost_total" if k == "cost" else k
		upd[key] = flt(cur.get(key)) + flt(v)
	decided = sum(flt(upd.get(k, cur.get(k))) for k in ("accepted", "partly_accepted", "rejected"))
	if decided:
		upd["acceptance_rate"] = round((flt(upd.get("accepted", cur.accepted)) + 0.5 * flt(upd.get("partly_accepted", cur.partly_accepted))) * 100 / decided, 1)
	if "runs" in inc:
		upd["last_run_on"] = now_datetime()
	frappe.db.set_value("GRC AI Automation", automation, upd, update_modified=False)


def _learn(automation):
	a = frappe.db.get_value("GRC AI Automation", automation, ["accepted", "partly_accepted", "rejected", "acceptance_rate",
		"auto_pause_below", "auto_pause_after", "paused", "title"], as_dict=True)
	decided = cint(a.accepted) + cint(a.partly_accepted) + cint(a.rejected)
	if cint(a.paused) or not flt(a.auto_pause_below) or decided < (cint(a.auto_pause_after) or 10):
		return
	if flt(a.acceptance_rate) < flt(a.auto_pause_below):
		why = _("Paused on {0}: reviewers accepted {1}% of {2} suggestions, below the {3}% floor. Check the skill prompt and the field mapping, then switch it back on.").format(
			nowdate(), a.acceptance_rate, decided, a.auto_pause_below)
		frappe.db.set_value("GRC AI Automation", automation, {"paused": 1, "paused_reason": why}, update_modified=False)
		clear_cache()
		for u in frappe.get_all("Has Role", filters={"role": "GRC Manager", "parenttype": "User"}, pluck="parent")[:20]:
			if u not in ("Administrator", "Guest"):
				frappe.get_doc({"doctype": "Notification Log", "for_user": u, "type": "Alert", "document_type": "GRC AI Automation",
					"document_name": automation, "subject": _("AI automation paused: {0}").format(a.title)[:140], "email_content": why}).insert(ignore_permissions=True)


@frappe.whitelist()
def resume(automation):
	a = frappe.get_doc("GRC AI Automation", automation)
	a.check_permission("write")
	frappe.db.set_value("GRC AI Automation", automation, {"paused": 0, "paused_reason": None, "accepted": 0, "partly_accepted": 0,
		"rejected": 0, "acceptance_rate": 0}, update_modified=False)
	clear_cache()
	return True


# ------------------------------------------------------------------ centre page and boot

@frappe.whitelist()
def centre(days=30):
	frappe.has_permission("GRC AI Automation", "read", throw=True)
	since = add_days(nowdate(), -cint(days or 30))
	autos = frappe.get_all("GRC AI Automation", fields=["name", "title", "title_ar", "category", "trigger", "reference_doctype", "enabled", "paused",
		"paused_reason", "apply_mode", "runs", "suggestions", "accepted", "partly_accepted", "rejected", "auto_applied", "acceptance_rate",
		"cost_total", "last_run_on", "minutes_saved"], order_by="category asc, title asc")
	sug = frappe.get_all("GRC AI Suggestion", filters={"creation": [">=", since]}, fields=["status", "creation", "automation"])
	by = {}
	for x in sug:
		by[x.status] = by.get(x.status, 0) + 1
	decided = sum(by.get(k, 0) for k in DECIDED)
	good = by.get("Accepted", 0) + by.get("Partly Accepted", 0) + by.get("Applied Automatically", 0)
	mins = {a.name: cint(a.minutes_saved) or 10 for a in autos}
	saved = sum(mins.get(x.automation, 10) for x in sug if x.status in ("Accepted", "Partly Accepted", "Applied Automatically"))
	weeks = [getdate(add_days(nowdate(), -7 * i)) for i in range(7, -1, -1)]
	wk = lambda d: max([w for w in weeks if w <= getdate(d)] or [weeks[0]])
	trend = {"labels": [w.strftime("%d %b") for w in weeks], "accepted": [0] * 8, "rejected": [0] * 8, "pending": [0] * 8}
	for x in frappe.get_all("GRC AI Suggestion", filters={"creation": [">=", weeks[0]]}, fields=["status", "creation"]):
		i = weeks.index(wk(x.creation))
		k = "accepted" if x.status in ("Accepted", "Partly Accepted", "Applied Automatically") else "rejected" if x.status in ("Rejected", "Undone") else "pending"
		trend[k][i] += 1
	cost = frappe.db.sql("""select coalesce(sum(i.cost_estimate),0) from `tabGRC AI Invocation` i where i.creation >= %s and
		exists (select 1 from `tabGRC AI Suggestion` s where s.invocation = i.name)""", since)[0][0]
	pending = frappe.get_all("GRC AI Suggestion", filters={"status": "Pending"}, fields=["name", "title", "automation", "confidence", "urgent",
		"reference_doctype", "reference_name", "assigned_to", "creation"], order_by="urgent desc, creation desc", limit=25)
	return {"automations": autos, "by_status": by, "suggestions": len(sug), "acceptance": round(good * 100 / (decided + by.get("Applied Automatically", 0))) if (decided + by.get("Applied Automatically", 0)) else None,
		"hours_saved": round(saved / 60, 1), "cost": round(flt(cost), 2), "pending": pending, "trend": trend,
		"enabled": globally_enabled(), "budget": flt(_setting("ai_automation_monthly_budget", 0)), "days": cint(days or 30)}


@frappe.whitelist()
def set_enabled(automation, enabled):
	a = frappe.get_doc("GRC AI Automation", automation)
	a.check_permission("write")
	a.enabled = cint(enabled)
	a.save()
	return a.enabled


def boot_session(bootinfo):
	try:
		bootinfo.grc_ai_auto_doctypes = sorted(set(frappe.get_all("GRC AI Automation", filters={"enabled": 1}, pluck="reference_doctype")) - {None})
	except Exception:
		bootinfo.grc_ai_auto_doctypes = []
