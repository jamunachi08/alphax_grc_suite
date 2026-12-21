# Copyright (c) 2026, Neotec Integrated Solutions
"""AI evaluations: check a skill (and the provider behind it) against test cases before trusting a change.

- A test set belongs to one AI skill. Each case holds the data given to the skill and a check: a rule (contains, does not
  contain, exact, regex, JSON keys, JSON value) or an AI judge with criteria.
- Run a set on any provider. Every case is a real, logged call; nothing is written to business records.
- Reviewers' decisions become cases: when an automation uses a set, accepted suggestions become "should look like this"
  cases and rejected ones "should avoid this, because..." cases (the reviewer's reason).
- Routes can require a pass: a route with a test set only switches to a provider that passed it in the last 90 days.
- Replay: run a past AI call again on another provider and compare the answers.
"""

import difflib
import json
import re

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, now_datetime

from alphax_grc_suite.ai import arabic

ADMIN = {"System Manager", "GRC Manager"}


def _require_admin():
	if not set(frappe.get_roles()) & ADMIN:
		frappe.throw(_("Only a GRC manager can run evaluations."), frappe.PermissionError)


# ---------------------------------------------------------------- checks (pure)

def _json(text):
	if isinstance(text, (dict, list)):
		return text
	from alphax_grc_suite.ai.gateway import parse_json

	return parse_json(text or "")


def _dig(obj, path):
	for part in (path or "").split("."):
		if isinstance(obj, dict):
			obj = obj.get(part)
		elif isinstance(obj, list) and part.isdigit() and int(part) < len(obj):
			obj = obj[int(part)]
		else:
			return None
	return obj


def rule_check(kind, expected, output):
	"""Returns (passed, score 0..100, reason)."""
	out, exp = arabic.normalize(output), arabic.normalize(expected)
	if kind == "Contains":
		items = [x.strip() for x in exp.split("|") if x.strip()]
		ok = any(i in out for i in items)
		return ok, 100 if ok else 0, _("found") if ok else _("expected text not found")
	if kind == "Does not contain":
		items = [x.strip() for x in exp.split("|") if x.strip()]
		hit = next((i for i in items if i in out), None)
		return not hit, 0 if hit else 100, _("contains {0}").format(hit) if hit else _("not present")
	if kind == "Exact":
		ok = out == exp
		return ok, 100 if ok else 0, _("exact match") if ok else _("differs")
	if kind == "Regex":
		try:
			ok = bool(re.search(expected or "", output or "", re.I | re.S))
		except re.error as e:
			return False, 0, _("bad pattern: {0}").format(e)
		return ok, 100 if ok else 0, _("pattern matched") if ok else _("pattern not matched")
	data = _json(output)
	if data is None:
		return False, 0, _("answer is not JSON")
	if kind == "JSON has keys":
		keys = [k.strip() for k in (expected or "").split(",") if k.strip()]
		missing = [k for k in keys if _dig(data, k) in (None, "", [])]
		score = round(100 * (len(keys) - len(missing)) / len(keys)) if keys else 100
		return not missing, score, _("missing: {0}").format(", ".join(missing)) if missing else _("all keys present")
	if kind == "JSON value":
		pairs = [p.split("=", 1) for p in (expected or "").split(";") if "=" in p]
		bad = [k.strip() for k, v in pairs if arabic.normalize(str(_dig(data, k.strip()))) != arabic.normalize(v)]
		score = round(100 * (len(pairs) - len(bad)) / len(pairs)) if pairs else 100
		return not bad, score, _("different: {0}").format(", ".join(bad)) if bad else _("values match")
	return False, 0, _("unknown check")


JUDGE_SYSTEM = ("You grade answers produced by an AI assistant for a governance, risk and compliance team in Saudi Arabia. "
	"Be strict and fair. Reply with one JSON object: {\"passed\": true or false, \"score\": 0-100, \"reason\": \"one sentence\"}.")


def judge(case, answer, provider=None):
	from alphax_grc_suite.ai import gateway

	prov = frappe.get_doc("GRC AI Provider", provider) if provider else gateway.resolve_provider(None, "GRC Assistant", "Confidential")[0]
	prompt = (f"Criteria for a good answer:\n{case.criteria or case.expected or 'A correct, specific answer that uses only the data given.'}\n\n"
		f"Data the assistant was given (excerpt):\n{(case.context_json or '')[:6000]}\n\nAnswer to grade:\n{(answer or '')[:8000]}")
	text, _usage, _meta = gateway.send(prov, prompt, JUDGE_SYSTEM, json_mode=True, classification="Confidential", feature="evaluation")
	d = _json(text) or {}
	score = max(0, min(100, flt(d.get("score"))))
	return bool(d.get("passed")) and score >= 50, score, str(d.get("reason") or "")[:500]


# ---------------------------------------------------------------- running

@frappe.whitelist()
def start(eval_set, provider=None, trigger="Manual"):
	_require_admin()
	s = frappe.get_doc("GRC AI Eval Set", eval_set)
	if not s.cases:
		frappe.throw(_("The test set has no cases yet."))
	run = frappe.get_doc({"doctype": "GRC AI Eval Run", "eval_set": s.name, "skill": s.skill, "provider": provider or None,
		"status": "Queued", "threshold": s.threshold or 80, "trigger": trigger, "total": len(s.cases)})
	run.insert(ignore_permissions=True)
	frappe.enqueue("alphax_grc_suite.ai.evals.execute", run=run.name, queue="long", timeout=3600, enqueue_after_commit=True,
		now=bool(frappe.flags.in_test))
	return run.name


def execute(run):
	from alphax_grc_suite.ai import gateway

	r = frappe.get_doc("GRC AI Eval Run", run)
	s = frappe.get_doc("GRC AI Eval Set", r.eval_set)
	r.db_set("status", "Running")
	results, scores = [], []
	try:
		for c in s.cases:
			try:
				ctx = json.loads(c.context_json or "{}")
				out = gateway.run_skill(s.skill, ctx, reference=("GRC AI Eval Run", r.name), provider_override=r.provider or None)
				answer = out.get("text") or ""
				if c.check_type == "AI judge":
					passed, score, reason = judge(c, answer, s.judge_provider)
				else:
					passed, score, reason = rule_check(c.check_type, c.expected, answer)
				results.append({"case_title": c.title or f"#{c.idx}", "passed": 1 if passed else 0, "score": score, "reason": reason,
					"output": answer[:20000], "invocation": out.get("invocation")})
			except Exception as e:
				frappe.db.rollback()
				results.append({"case_title": c.title or f"#{c.idx}", "passed": 0, "score": 0, "reason": _("error: {0}").format(str(e)[:300])})
			scores.append(flt(results[-1]["score"]))
		avg = round(sum(scores) / len(scores), 1) if scores else 0
		npass = sum(1 for x in results if x["passed"])
		ok = avg >= flt(r.threshold or 80)
		r.reload()
		r.update({"results": results, "score": avg, "passed_count": npass, "status": "Passed" if ok else "Failed"})
		r.save(ignore_permissions=True)
		frappe.db.set_value("GRC AI Eval Set", s.name, {"last_run": r.name, "last_score": avg, "last_passed": 1 if ok else 0,
			"last_provider": r.provider}, update_modified=False)
	except Exception as e:
		frappe.db.rollback()
		frappe.db.set_value("GRC AI Eval Run", r.name, {"status": "Error", "error": str(e)[:1000]})
		frappe.log_error(title=f"AI evaluation failed: {run}")
	frappe.db.commit()
	return r.name


def passed_on(eval_set, provider, days=90):
	return frappe.db.get_value("GRC AI Eval Run", {"eval_set": eval_set, "provider": provider, "status": "Passed",
		"creation": [">=", add_days(now_datetime(), -days)]}, "name")


def check_route(route):
	"""A route with a test set only takes a provider that passed it recently."""
	if not route.eval_set or not route.provider or not cint(route.enabled):
		return
	before = route.get_doc_before_save()
	if before and before.provider == route.provider and cint(before.enabled) and before.eval_set == route.eval_set:
		return
	if not passed_on(route.eval_set, route.provider):
		frappe.throw(_("Provider {0} has not passed the test set {1} in the last 90 days. Run the evaluation on it first.").format(
			route.provider, route.eval_set), title=_("Evaluation required"))


# ---------------------------------------------------------------- learning from reviews

def collect(suggestion, status):
	"""Called when a reviewer decides on an automation's suggestion."""
	s = frappe.get_doc("GRC AI Suggestion", suggestion) if isinstance(suggestion, str) else suggestion
	eval_set = frappe.db.get_value("GRC AI Automation", s.automation, "eval_set")
	if not eval_set or not s.context_json:
		return None
	es = frappe.get_doc("GRC AI Eval Set", eval_set)
	if not cint(es.collect_from_reviews):
		return None
	if status in ("Accepted", "Partly Accepted"):
		kept = {r.fieldname: r.suggested_value for r in s.fields if cint(r.applied)}
		criteria = _("A reviewer accepted these values for this record: {0}. A good answer reaches the same conclusions.").format(
			json.dumps(kept, ensure_ascii=False) if kept else (s.summary or ""))
		src = "Accepted suggestion"
	else:
		criteria = _("A reviewer rejected this answer: {0}. Reason: {1}. A good answer avoids that mistake.").format(
			(s.summary or json.dumps({r.fieldname: r.suggested_value for r in s.fields}, ensure_ascii=False))[:600], s.reject_reason or "-")
		src = "Rejected suggestion"
	es.append("cases", {"title": (s.title or s.name)[:140], "check_type": "AI judge", "criteria": criteria[:2000],
		"context_json": s.context_json, "source": src, "source_suggestion": s.name})
	collected = [c for c in es.cases if c.source != "Manual"]
	limit = cint(es.max_cases) or 60
	if len(collected) > limit:
		drop = {c.name for c in collected[: len(collected) - limit]}
		es.cases = [c for c in es.cases if c.name not in drop]
	es.flags.ignore_permissions = True
	es.save()
	return es.name


# ---------------------------------------------------------------- replay

@frappe.whitelist()
def replay(invocation, provider):
	"""Send a past AI call's prompt to another provider and compare the answers. Nothing is written."""
	_require_admin()
	from alphax_grc_suite.ai import gateway

	inv = frappe.get_doc("GRC AI Invocation", invocation)
	prov = frappe.get_doc("GRC AI Provider", provider)
	if gateway._rank(inv.data_classification or "Confidential") > gateway._rank(prov.max_classification or "Internal"):
		frappe.throw(_("Provider {0} may not receive {1} data.").format(prov.name, inv.data_classification))
	text, usage, meta = gateway.send(prov, inv.prompt or "", "", json_mode=bool(inv.parsed), classification=inv.data_classification or "Confidential",
		feature="replay")
	ratio = difflib.SequenceMatcher(None, arabic.normalize(inv.response or ""), arabic.normalize(text or "")).ratio()
	a, b = _json(inv.response), _json(text)
	keys = None
	if isinstance(a, dict) and isinstance(b, dict):
		keys = {k: {"original": a.get(k), "replay": b.get(k)} for k in sorted(set(a) | set(b)) if str(a.get(k)) != str(b.get(k))}
	return {"original": inv.response, "replay": text, "similarity": round(ratio * 100), "differences": keys,
		"provider": meta.get("provider"), "tokens": usage}
