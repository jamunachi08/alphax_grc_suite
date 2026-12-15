# Copyright (c) 2026, Neotec Integrated Solutions
"""Every AI call in the app goes through here.

resolve provider (route by skill / agent / classification / client) -> render the skill prompt ->
call the provider over plain HTTPS -> log a GRC AI Invocation -> parse JSON -> return a *draft*.
Nothing here writes to business records: the caller shows the draft and a person accepts it.
"""

import json
import re
import time

import frappe
from frappe import _
from frappe.utils import cint, flt, now_datetime, nowdate

CLASS_ORDER = ["Public", "Internal", "Confidential", "Restricted", "Secret"]


def _rank(c):
	return CLASS_ORDER.index(c) if c in CLASS_ORDER else 1


def is_enabled():
	if frappe.db.exists("GRC AI Provider", {"enabled": 1}):
		return True
	s = frappe.get_cached_doc("GRC Settings")
	return bool(cint(s.get("ai_review_enabled")) and s.get("ai_base_url") and s.get("ai_model"))


class _LegacyProvider(frappe._dict):
	"""The single endpoint configured in GRC Settings (releases before 2.0) behaves as an OpenAI-compatible provider."""

	def get_password(self, *_a, **_k):
		return frappe.get_cached_doc("GRC Settings").get_password("ai_api_key", raise_exception=False)


def _legacy_provider():
	s = frappe.get_cached_doc("GRC Settings")
	if not (s.get("ai_base_url") and s.get("ai_model")):
		return None
	return _LegacyProvider(name=None, provider_type="OpenAI-Compatible", base_url=s.ai_base_url, model=s.ai_model,
		max_classification="Confidential", temperature=0, max_tokens=2048, timeout_seconds=90)


def resolve_provider(skill=None, agent=None, classification="Internal", client=None):
	routes = frappe.get_all("GRC AI Route", filters={"enabled": 1},
		fields=["name", "provider", "data_classification", "agent", "skill", "client", "priority"], order_by="priority asc")
	best, best_score = None, -1
	for r in routes:
		if r.skill and r.skill != skill:
			continue
		if r.agent and r.agent != agent:
			continue
		if r.client and r.client != client:
			continue
		if r.data_classification and r.data_classification != classification:
			continue
		score = (8 if r.skill else 0) + (4 if r.client else 0) + (2 if r.agent else 0) + (1 if r.data_classification else 0)
		if score > best_score:
			best, best_score = r, score
	if best:
		provider, route = frappe.get_doc("GRC AI Provider", best.provider), best.name
	else:
		route = None
		name = frappe.db.get_value("GRC AI Provider", {"enabled": 1, "is_default": 1}) or frappe.db.get_value("GRC AI Provider", {"enabled": 1})
		provider = frappe.get_doc("GRC AI Provider", name) if name else _legacy_provider()
	if not provider:
		frappe.throw(_("No AI provider is configured. Add one in GRC AI Provider."), title=_("AI not configured"))
	if provider.get("name") and not cint(provider.enabled):
		frappe.throw(_("AI provider {0} is disabled.").format(provider.name))
	if _rank(classification) > _rank(provider.max_classification or "Internal"):
		frappe.throw(_("Provider {0} may not receive {1} data (allowed up to {2}). Add a route to an approved provider.").format(
			provider.get("name") or "default", classification, provider.max_classification))
	return provider, route


def complete(provider, prompt, system="", json_mode=True):
	"""Return (text, usage dict). Plain HTTPS, no vendor SDK required."""
	import requests

	key = provider.get_password("api_key", raise_exception=False) if provider.get("name") else provider.get_password()
	timeout = cint(provider.timeout_seconds) or 90
	temperature = flt(provider.temperature)
	max_tokens = cint(provider.max_tokens) or 2048
	ptype = provider.provider_type
	if ptype == "Anthropic":
		url = (provider.base_url or "https://api.anthropic.com").rstrip("/") + "/v1/messages"
		sys_text = system + ("\nRespond with one valid JSON object and nothing else." if json_mode else "")
		r = requests.post(url, timeout=timeout, headers={"x-api-key": key or "", "anthropic-version": "2023-06-01",
			"content-type": "application/json"}, json={"model": provider.model, "max_tokens": max_tokens,
			"temperature": temperature, "system": sys_text, "messages": [{"role": "user", "content": prompt}]})
		r.raise_for_status()
		data = r.json()
		text = "".join(b.get("text", "") for b in data.get("content", []) if b.get("type") == "text")
		u = data.get("usage") or {}
		return text, {"input": cint(u.get("input_tokens")), "output": cint(u.get("output_tokens"))}
	messages = ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": prompt}]
	body = {"messages": messages, "temperature": temperature, "max_tokens": max_tokens}
	if ptype == "Azure OpenAI":
		url = f"{provider.base_url.rstrip('/')}/openai/deployments/{provider.model}/chat/completions?api-version={provider.api_version or '2024-10-21'}"
		headers = {"api-key": key or "", "Content-Type": "application/json"}
	else:
		url = provider.base_url.rstrip("/") + "/chat/completions"
		headers = {"Authorization": f"Bearer {key or 'none'}", "Content-Type": "application/json"}
		body["model"] = provider.model
	if json_mode:
		body["response_format"] = {"type": "json_object"}
	r = requests.post(url, timeout=timeout, headers=headers, json=body)
	if r.status_code == 400 and json_mode:  # some gateways reject response_format; retry without it
		body.pop("response_format", None)
		r = requests.post(url, timeout=timeout, headers=headers, json=body)
	r.raise_for_status()
	data = r.json()
	u = data.get("usage") or {}
	return data["choices"][0]["message"]["content"] or "", {"input": cint(u.get("prompt_tokens")), "output": cint(u.get("completion_tokens"))}


def parse_json(text):
	if not text:
		return None
	t = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.S)
	try:
		return json.loads(t)
	except Exception:
		m = re.search(r"\{.*\}", t, re.S)
		if m:
			try:
				return json.loads(m.group(0))
			except Exception:
				return None
	return None


def _clip(value, limit):
	s = value if isinstance(value, str) else json.dumps(value, default=str, ensure_ascii=False, indent=1)
	return s if len(s) <= limit else s[:limit] + "\n...[truncated]"


def run_skill(skill_code, context, reference=None, client=None, lang="en", classification=None):
	"""Run a seeded or custom GRC AI Skill. Returns {"text", "data", "invocation", "requires_review"}."""
	skill = frappe.get_cached_doc("GRC AI Skill", skill_code)
	if not cint(skill.enabled):
		frappe.throw(_("AI skill {0} is disabled.").format(skill_code))
	classification = classification or skill.data_classification or "Confidential"
	provider, route = resolve_provider(skill.name, skill.agent, classification, client)
	limit = cint(frappe.db.get_single_value("GRC Settings", "ai_max_chars")) or 24000
	ctx = {k: _clip(v, limit) if not isinstance(v, (int, float)) else v for k, v in (context or {}).items()}
	prompt = frappe.render_template(skill.user_prompt or "{{ context }}", {"context": ctx, "doc": ctx.get("doc"),
		"lang": "Arabic" if lang == "ar" else "English", "today": nowdate(), **ctx})
	system = (skill.system_prompt or "") + ("\nWrite all narrative values in Arabic (Modern Standard Arabic)." if lang == "ar" else "")
	inv = frappe.get_doc({"doctype": "GRC AI Invocation", "skill": skill.name, "agent": skill.agent, "status": "Pending",
		"review_status": "Draft" if cint(skill.requires_review) else "Not Required",
		"reference_doctype": reference[0] if reference else None, "reference_name": reference[1] if reference else None,
		"client": client, "user": frappe.session.user, "provider": provider.get("name"), "model": provider.model, "route": route,
		"data_classification": classification, "language": lang, "prompt": (system + "\n\n" + prompt)[:200000]})
	inv.insert(ignore_permissions=True)
	start = time.time()
	try:
		text, usage = complete(provider, prompt, system, json_mode=skill.output_format == "JSON")
	except Exception as e:
		inv.db_set({"status": "Failed", "error": str(e)[:1000], "duration_ms": int((time.time() - start) * 1000)})
		frappe.db.commit()
		frappe.log_error(title=f"AI skill {skill_code} failed")
		frappe.throw(_("The AI provider returned an error: {0}").format(str(e)[:300]))
	data = parse_json(text) if skill.output_format == "JSON" else None
	cost = 0
	if provider.get("name"):
		cost = (usage["input"] * flt(provider.cost_per_m_input) + usage["output"] * flt(provider.cost_per_m_output)) / 1_000_000
	inv.db_set({"status": "Success", "response": text[:200000], "parsed": json.dumps(data, ensure_ascii=False, indent=1) if data is not None else None,
		"input_tokens": usage["input"], "output_tokens": usage["output"], "duration_ms": int((time.time() - start) * 1000),
		"cost_estimate": round(cost, 6)})
	return {"text": text, "data": data, "invocation": inv.name, "requires_review": cint(skill.requires_review)}


def chat(messages, json_mode=True, timeout=90):
	"""Compatibility shim for callers written against utils.llm.chat (evidence pre-review, questionnaire drafts)."""
	provider, _route = resolve_provider(None, "GRC Assistant", "Confidential")
	system = "\n".join(m["content"] for m in messages if m["role"] == "system")
	user = "\n\n".join(m["content"] for m in messages if m["role"] != "system")
	text, _usage = complete(provider, user, system, json_mode=json_mode)
	return text


def mark_review(invocation, status, note=None):
	if status not in ("Accepted", "Edited and Accepted", "Rejected"):
		frappe.throw(_("Invalid review status"))
	inv = frappe.get_doc("GRC AI Invocation", invocation)
	if inv.user != frappe.session.user and not set(frappe.get_roles()) & {"GRC Manager", "Chief Audit Executive", "Audit Manager", "System Manager"}:
		frappe.throw(_("Only the requester or an audit manager can review this output."), frappe.PermissionError)
	inv.db_set({"review_status": status, "reviewed_by": frappe.session.user, "reviewed_on": now_datetime(), "review_note": note})
	return inv.name
