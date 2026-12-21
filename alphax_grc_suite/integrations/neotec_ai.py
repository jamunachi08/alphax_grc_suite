# Copyright (c) 2026, Neotec Integrated Solutions
"""Optional link to Neotec AI, when it is installed on the same site.

Two things, both through Neotec AI's published hooks (no hard dependency: without Neotec AI nothing here runs):

1. Connected app (`neotec_ai_integrations`): GRC Settings -> AI engine = "Neotec AI" sends every GRC AI call through Neotec
   AI's governed gateway, so its providers, routes, budgets, residency rules, masking and call log apply. "Built-in" keeps
   the GRC Suite's own gateway. Connecting from Neotec AI's AI Settings page copies the GRC default provider across once.

2. Coworker tools (`neotec_ai_tools`): the GRC agent tools (risks, requirements, controls, overdue items, readiness, finding
   and risk proposals) become tools for Neotec AI coworkers, in chat, on phone channels and in flows. Every tool runs as the
   user, through GRC permissions; changes stay two-step (a proposal, then apply with its token), and apply is granted in
   Ask mode so a person confirms it.
"""

import frappe

APP = "alphax_grc_suite"
ON, OFF = "Neotec AI", "Built-in"


def _label():
	try:
		from alphax_grc_suite.utils.brand import brand

		return brand().name
	except Exception:
		return "GRC Suite"


def spec():
	return {
		"app": APP,
		"label": _label(),
		"description": "Governance, risk, compliance and internal audit: AI skills, automations and agents.",
		"settings_doctype": "GRC Settings",
		"field": "ai_engine",
		"on_value": ON,
		"off_value": OFF,
		"route_key": APP,
		"managed_fields": [],
		"import_provider": "alphax_grc_suite.integrations.neotec_ai.own_provider",
		"settings_route": "/app/grc-settings",
	}


def own_provider():
	"""The GRC default provider, in Neotec AI's Coworker Provider shape (copied once when connecting)."""
	name = frappe.db.get_value("GRC AI Provider", {"enabled": 1, "is_default": 1}) or frappe.db.get_value("GRC AI Provider", {"enabled": 1})
	if not name:
		return None
	p = frappe.get_doc("GRC AI Provider", name)
	where = {"KSA (in-Kingdom)": "In Kingdom (KSA)", "On-Premises": "On-Premises"}.get(p.hosting_region, "External")
	return {"provider_name": f"{_label()} ({p.model})", "provider_type": {"OpenAI-Compatible": "OpenAI Compatible"}.get(p.provider_type, p.provider_type),
		"base_url": p.base_url, "model": p.model, "data_location": where, "temperature": p.temperature or 0.2,
		"timeout": p.timeout_seconds or 120, "api_key": p.get_password("api_key", raise_exception=False)}


def installed():
	return "neotec_ai" in frappe.get_installed_apps()


def connected():
	"""GRC is set to send its AI calls through Neotec AI (and Neotec AI is installed). Calls then never fall back to the
	GRC providers: when Neotec AI is switched off they stop with its message, as Neotec AI's connected-app rules require."""
	try:
		return frappe.db.get_single_value("GRC Settings", "ai_engine") == ON and installed()
	except Exception:
		return False


def ready():
	"""Connected and Neotec AI will accept calls now: its coworker switch and its shared gateway are both on."""
	if not connected():
		return False
	try:
		from neotec_ai.platform import shared

		if not shared.available():
			return False
		try:
			from neotec_ai.platform import gateway as nx_gateway

			return bool(nx_gateway.enabled())
		except ImportError:
			return True
	except Exception:
		return False


def complete(system, user, feature, json_mode=True, reference=None, classification="Confidential"):
	"""One call through Neotec AI. Returns (text, usage, provider label, model)."""
	from neotec_ai.platform import shared

	c = shared.complete(system, user, app=APP, feature=feature or "grc", json_mode=json_mode,
		reference=tuple(reference) if reference else None, sensitive=classification in ("Confidential", "Restricted", "Secret"))
	return c.text or "", {"input": int(c.tokens_in or 0), "output": int(c.tokens_out or 0)}, c.provider or "Neotec AI", c.model or ""


# ---------------------------------------------------------------- coworker tools

# change data: a person confirms (Ask). Proposals only preview a change and return a token, so they read.
_WRITE = {"apply_proposal", "run_check", "pre_review_evidence"}


def coworker_tools():
	"""GRC agent tools offered to Neotec AI coworkers."""
	from alphax_grc_suite.api import agent

	out = []
	for name, t in agent.TOOLS.items():
		schema = t["schema"]
		props = dict((schema.get("inputSchema") or {}).get("properties") or {})
		props["__required__"] = list((schema.get("inputSchema") or {}).get("required") or [])
		write = name in _WRITE
		out.append({
			"name": name if name.startswith("grc_") else f"grc_{name}",
			"label": name.replace("_", " ").capitalize(),
			"description": schema.get("description") or name,
			"category": "KSA Compliance",
			"parameters": props,
			"fn": _runner(name),
			"is_write": write,
			"risk": "Medium" if write or name.startswith("propose_") else "Low",
			"grant_to": {"General Assistant": "Ask" if write else "Default"},
		})
	return out


def _runner(tool_name):
	def run(**kwargs):
		from alphax_grc_suite.api import agent

		return agent.call(tool_name, kwargs)

	run.__name__ = f"grc_{tool_name}"
	return run
