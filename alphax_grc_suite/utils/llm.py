"""Provider-agnostic chat completion (any OpenAI-compatible endpoint configured in GRC Settings)."""

import frappe
from frappe.utils import cint


def enabled():
	s = frappe.get_cached_doc("GRC Settings")
	return bool(cint(s.ai_review_enabled) and s.ai_base_url and s.ai_model)


def chat(messages, json_mode=True, timeout=90):
	import requests

	s = frappe.get_cached_doc("GRC Settings")
	key = s.get_password("ai_api_key", raise_exception=False)
	body = {"model": s.ai_model, "messages": messages, "temperature": 0}
	if json_mode:
		body["response_format"] = {"type": "json_object"}
	resp = requests.post((s.ai_base_url or "").rstrip("/") + "/chat/completions", timeout=timeout,
		headers={"Authorization": f"Bearer {key}", "Content-Type": "application/json"}, json=body)
	resp.raise_for_status()
	return resp.json()["choices"][0]["message"]["content"]
