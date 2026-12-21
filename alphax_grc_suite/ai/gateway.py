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


def _via_neotec():
	from alphax_grc_suite.integrations import neotec_ai

	return neotec_ai.connected()


def is_enabled():
	if _via_neotec():
		from alphax_grc_suite.integrations import neotec_ai

		return neotec_ai.ready()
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
	from alphax_grc_suite.ai.fit import fit

	return fit(value, limit)


IN_KINGDOM = ("KSA (in-Kingdom)", "On-Premises")


def _mask_personal_for(provider):
	mode = frappe.db.get_single_value("GRC Settings", "ai_mask_personal") or "Outside the Kingdom"
	if mode == "Off":
		return False
	if mode == "Always":
		return True
	return (provider.get("hosting_region") if provider else None) not in IN_KINGDOM


def _guard_on():
	v = frappe.db.get_single_value("GRC Settings", "ai_injection_guard")
	return True if v is None else bool(cint(v))


def _candidates(first, classification):
	"""The chosen provider, then other enabled providers allowed for this classification (default first)."""
	out = [first]
	if not first.get("name"):
		return out
	for name in frappe.get_all("GRC AI Provider", filters={"enabled": 1, "name": ["!=", first.name]}, pluck="name", order_by="is_default desc, name asc"):
		p = frappe.get_cached_doc("GRC AI Provider", name)
		if _rank(classification) <= _rank(p.max_classification or "Internal"):
			out.append(p)
	return out


def send(provider, prompt, system="", json_mode=True, classification="Confidential", feature=None, reference=None):
	"""The one protected call. Returns (text, usage, meta).

	meta: engine, provider (name used), model, masked (count), fell_back_from, injection (phrases found in the prompt data).
	Built-in engine: secrets always masked; personal data masked when the provider is outside the Kingdom (setting);
	a provider that keeps failing is paused and the next allowed provider answers. Neotec AI engine: Neotec AI's own routing,
	residency and masking apply; secrets are still masked here.
	"""
	from alphax_grc_suite.ai import breaker, shield
	from alphax_grc_suite.integrations import neotec_ai

	meta = {"engine": "Built-in", "provider": provider.get("name") if provider else None, "model": provider.model if provider else None,
		"masked": 0, "fell_back_from": None}
	system = ((shield.GUARD + "\n\n") if _guard_on() else "") + (system or "")
	if neotec_ai.connected():
		text, usage, pname, model = neotec_ai.complete(system, shield.mask_secrets(prompt), feature, json_mode, reference, classification)
		meta.update({"engine": "Neotec AI", "provider": None, "provider_label": pname, "model": model})
		return text, usage, meta
	last_error, tried = None, []
	for cand in _candidates(provider, classification):
		name = cand.get("name")
		if breaker.paused(name):
			tried.append(name)
			continue
		vault = shield.Vault()
		masked_prompt = shield.protect(prompt, _mask_personal_for(cand), vault)
		masked_system = shield.mask_secrets(system)
		try:
			text, usage = complete(cand, masked_prompt, masked_system, json_mode=json_mode)
		except Exception as e:
			last_error = e
			if breaker.counts(e):
				breaker.failed(name, str(e))
				tried.append(name)
				continue
			raise
		breaker.succeeded(name)
		meta.update({"provider": name, "model": cand.model, "masked": len(vault), "sent_prompt": masked_prompt,
			"fell_back_from": ", ".join(t for t in tried if t) or None})
		return shield.unmask(text, vault), usage, meta
	if last_error:
		raise last_error
	frappe.throw(_("Every allowed AI provider is paused after repeated failures. Try again in a few minutes."), title=_("AI paused"))


def run_skill(skill_code, context, reference=None, client=None, lang="en", classification=None, provider_override=None):
	"""Run a seeded or custom GRC AI Skill. Returns {"text", "data", "invocation", "requires_review", "injection"}."""
	from alphax_grc_suite.ai import shield

	skill = frappe.get_cached_doc("GRC AI Skill", skill_code)
	if not cint(skill.enabled):
		frappe.throw(_("AI skill {0} is disabled.").format(skill_code))
	classification = classification or skill.data_classification or "Confidential"
	if provider_override:
		provider, route = frappe.get_doc("GRC AI Provider", provider_override), None
		if _via_neotec():
			frappe.throw(_("AI calls go through Neotec AI; choose the provider there."))
		if _rank(classification) > _rank(provider.max_classification or "Internal"):
			frappe.throw(_("Provider {0} may not receive {1} data.").format(provider.name, classification))
	elif _via_neotec():
		provider, route = frappe._dict(name=None, model=None, hosting_region=None), None
	else:
		provider, route = resolve_provider(skill.name, skill.agent, classification, client)
	limit = cint(frappe.db.get_single_value("GRC Settings", "ai_max_chars")) or 24000
	ctx = {k: _clip(v, limit) if not isinstance(v, (int, float)) else v for k, v in (context or {}).items()}
	injection = shield.detect("\n".join(str(v) for k, v in ctx.items() if k != "feedback_from_reviewers"))
	prompt = frappe.render_template(skill.user_prompt or "{{ context }}", {"context": ctx, "doc": ctx.get("doc"),
		"lang": "Arabic" if lang == "ar" else "English", "today": nowdate(), **ctx})
	system = (skill.system_prompt or "") + ("\nWrite all narrative values in Arabic (Modern Standard Arabic)." if lang == "ar" else "")
	inv = frappe.get_doc({"doctype": "GRC AI Invocation", "skill": skill.name, "agent": skill.agent, "status": "Pending",
		"review_status": "Draft" if cint(skill.requires_review) else "Not Required",
		"reference_doctype": reference[0] if reference else None, "reference_name": reference[1] if reference else None,
		"client": client, "user": frappe.session.user, "provider": provider.get("name"), "model": provider.model, "route": route,
		"data_classification": classification, "language": lang, "injection_suspected": 1 if injection else 0,
		"injection_notes": "; ".join(injection) or None, "prompt": shield.mask_secrets(system + "\n\n" + prompt)[:200000]})
	inv.insert(ignore_permissions=True)
	start = time.time()
	try:
		text, usage, meta = send(provider, prompt, system, json_mode=skill.output_format == "JSON", classification=classification,
			feature=skill.name, reference=reference)
	except Exception as e:
		inv.db_set({"status": "Failed", "error": str(e)[:1000], "duration_ms": int((time.time() - start) * 1000)})
		frappe.db.commit()
		frappe.log_error(title=f"AI skill {skill_code} failed")
		frappe.throw(_("The AI provider returned an error: {0}").format(str(e)[:300]))
	data = parse_json(text) if skill.output_format == "JSON" else None
	cost = 0
	used = frappe.get_cached_doc("GRC AI Provider", meta["provider"]) if meta.get("provider") else None
	if used:
		cost = (usage["input"] * flt(used.cost_per_m_input) + usage["output"] * flt(used.cost_per_m_output)) / 1_000_000
	upd = {"status": "Success", "response": text[:200000], "parsed": json.dumps(data, ensure_ascii=False, indent=1) if data is not None else None,
		"input_tokens": usage["input"], "output_tokens": usage["output"], "duration_ms": int((time.time() - start) * 1000),
		"cost_estimate": round(cost, 6), "engine": meta["engine"], "masked_values": meta.get("masked") or 0,
		"fell_back_from": meta.get("fell_back_from"), "provider": meta.get("provider"), "model": meta.get("model") or provider.model}
	if meta.get("masked"):
		upd["prompt"] = shield.mask_secrets(system + "\n\n" + meta["sent_prompt"])[:200000]  # the log shows what left the site
	inv.db_set(upd)
	return {"text": text, "data": data, "invocation": inv.name, "requires_review": cint(skill.requires_review), "injection": injection}


def chat(messages, json_mode=True, timeout=90):
	"""Compatibility shim for callers written against utils.llm.chat (evidence pre-review, questionnaire drafts)."""
	provider = frappe._dict(name=None, model=None) if _via_neotec() else resolve_provider(None, "GRC Assistant", "Confidential")[0]
	system = "\n".join(m["content"] for m in messages if m["role"] == "system")
	user = "\n\n".join(m["content"] for m in messages if m["role"] != "system")
	text, _usage, _meta = send(provider, user, system, json_mode=json_mode, classification="Confidential", feature="assistant")
	return text


def mark_review(invocation, status, note=None):
	if status not in ("Accepted", "Edited and Accepted", "Rejected"):
		frappe.throw(_("Invalid review status"))
	inv = frappe.get_doc("GRC AI Invocation", invocation)
	if inv.user != frappe.session.user and not set(frappe.get_roles()) & {"GRC Manager", "Chief Audit Executive", "Audit Manager", "System Manager"}:
		frappe.throw(_("Only the requester or an audit manager can review this output."), frappe.PermissionError)
	inv.db_set({"review_status": status, "reviewed_by": frappe.session.user, "reviewed_on": now_datetime(), "review_note": note})
	return inv.name
