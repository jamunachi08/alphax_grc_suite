"""Agent / MCP tool surface for GRC Suite.

Designed to be registered by an MCP bridge (for example the Neotec ERP MCP
server) or called by any assistant through REST:

	GET  /api/method/alphax_grc_suite.api.agent.manifest
	POST /api/method/alphax_grc_suite.api.agent.call   {"tool": "...", "arguments": {...}}

Every tool runs as the calling user, so Frappe permissions apply. Tools that
change data are two-step (human in the loop): the first call returns a
preview with a diff and a one-time token; nothing is written until
`apply_proposal` is called with that token.
"""

import json

import frappe
from frappe import _
from frappe.utils import cint

from alphax_grc_suite.utils.permissions import has_app_permission

PROPOSAL_TTL = 15 * 60
RISK_EDITABLE = {"status", "risk_owner", "inherent_likelihood", "inherent_impact", "treatment",
	"treatment_notes", "target_score", "next_review_date", "cause", "event", "consequence"}
TOOLS = {}


def tool(name, description, properties=None, required=None, writes=False):
	def wrap(fn):
		TOOLS[name] = {
			"fn": fn, "writes": writes,
			"schema": {"name": name, "description": description, "inputSchema": {
				"type": "object", "properties": properties or {}, "required": required or []}},
		}
		return fn
	return wrap


@frappe.whitelist()
def manifest():
	_guard()
	return [t["schema"] for t in TOOLS.values()]


@frappe.whitelist(methods=["POST"])
def call(tool, arguments=None):
	_guard()
	if tool not in TOOLS:
		frappe.throw(_("Unknown tool {0}").format(tool))
	args = json.loads(arguments) if isinstance(arguments, str) else (arguments or {})
	return TOOLS[tool]["fn"](**args)


def _guard():
	if not has_app_permission():
		frappe.throw(_("Not permitted"), frappe.PermissionError)


def _propose(kind, payload, diff, summary):
	token = frappe.generate_hash(length=24)
	frappe.cache.set_value(f"grc_proposal:{token}", {"kind": kind, "payload": payload, "user": frappe.session.user},
		expires_in_sec=PROPOSAL_TTL)
	return {"requires_confirmation": True, "token": token, "summary": summary, "diff": diff,
		"expires_in_minutes": PROPOSAL_TTL // 60,
		"next_step": "Show the diff to the user. Call apply_proposal with this token only after they approve."}


# ── Read tools ─────────────────────────────────────────────────────────────

@tool("grc_summary", "Headline GRC posture: KPIs, top residual risks and framework readiness.")
def grc_summary():
	from alphax_grc_suite.api.cockpit import kpis, readiness_all, top_risks
	return {"kpis": kpis(), "top_risks": top_risks(limit=5), "readiness": readiness_all()}


@tool("framework_readiness", "Readiness score (0-100) for one framework with its four components.",
	{"framework": {"type": "string", "description": "GRC Framework code, e.g. NCA-ECC-2"}}, ["framework"])
def framework_readiness(framework):
	from alphax_grc_suite.api.cockpit import readiness
	return readiness(framework)


@tool("search_requirements", "Search framework requirements by text or reference.",
	{"query": {"type": "string"}, "framework": {"type": "string"}, "limit": {"type": "integer"}}, ["query"])
def search_requirements(query, framework=None, limit=20):
	filters = {"framework": framework} if framework else {}
	q = f"%{query}%"
	n = min(cint(limit) or 20, 100)
	rows = frappe.get_list("GRC Requirement", filters=filters,
		or_filters={"title": ("like", q), "ref_id": ("like", q), "description": ("like", q)},
		fields=["name", "framework", "ref_id", "title", "level"], limit=n)
	return rows if len(rows) >= n else _merge(rows, _ranked("GRC Requirement", query, filters, ["name", "framework", "ref_id", "title", "level"], n), n)


def _ranked(doctype, query, filters, fields, n):
	"""Meaning-based matching across English and Arabic spelling variants, when plain text search finds too little."""
	from alphax_grc_suite.utils.textmatch import Index

	meta = frappe.get_meta(doctype)
	text_fields = [f for f in ("title", "title_ar", "description", "description_ar", "domain", "objective") if meta.has_field(f) or f == "title"]
	cands = frappe.get_list(doctype, filters=filters, fields=list(dict.fromkeys(fields + text_fields)), limit=3000)
	if not cands:
		return []
	ix = Index([(c.name, " ".join(str(c.get(f) or "") for f in text_fields)) for c in cands])
	by = {c.name: c for c in cands}
	return [{**{f: by[k].get(f) for f in fields}, "match": score} for k, score in ix.search(query, top=n) if score >= 15]


def _merge(first, more, n):
	seen = {r.name if hasattr(r, "name") else r["name"] for r in first}
	return list(first) + [r for r in more if r["name"] not in seen][: max(n - len(first), 0)]


@tool("search_controls", "Search the internal control library, including which frameworks each control satisfies.",
	{"query": {"type": "string"}, "limit": {"type": "integer"}}, ["query"])
def search_controls(query, limit=20):
	q = f"%{query}%"
	n = min(cint(limit) or 20, 100)
	fields = ["name", "title", "status", "effectiveness_pct", "mapped_frameworks", "control_owner"]
	rows = frappe.get_list("GRC Control", or_filters={"title": ("like", q), "name": ("like", q), "domain": ("like", q)}, fields=fields, limit=n)
	return rows if len(rows) >= n else _merge(rows, _ranked("GRC Control", query, {}, fields, n), n)


@tool("list_risks", "List risks with optional filters.",
	{"rating": {"type": "string", "enum": ["Low", "Medium", "High", "Critical"]}, "owner": {"type": "string"},
	 "outside_appetite": {"type": "boolean"}, "limit": {"type": "integer"}})
def list_risks(rating=None, owner=None, outside_appetite=False, limit=25):
	f = {"status": ("!=", "Closed")}
	if rating:
		f["residual_rating"] = rating
	if owner:
		f["risk_owner"] = owner
	if outside_appetite:
		f["within_appetite"] = 0
	return frappe.get_list("GRC Risk", filters=f, fields=["name", "title", "risk_owner", "inherent_score",
		"residual_score", "residual_rating", "treatment", "status"], order_by="residual_score desc",
		limit=min(cint(limit) or 25, 200))


@tool("get_risk", "Full detail of one risk including controls and open actions.",
	{"name": {"type": "string"}}, ["name"])
def get_risk(name):
	doc = frappe.get_doc("GRC Risk", name)
	doc.check_permission("read")
	out = doc.as_dict(no_default_fields=True)
	out["actions"] = frappe.get_list("GRC Action", filters={"reference_doctype": "GRC Risk", "reference_name": name},
		fields=["name", "title", "status", "due_date", "action_owner"])
	return out


@tool("gap_summary", "Gaps (not/partially implemented requirements) of an assessment.",
	{"assessment": {"type": "string"}}, ["assessment"])
def gap_summary(assessment):
	doc = frappe.get_doc("GRC Assessment", assessment)
	doc.check_permission("read")
	gaps = [{"ref": r.ref_id, "title": r.requirement_title, "status": r.status, "controls": r.mapped_controls,
		"finding": r.finding} for r in doc.items if r.status in ("Not Implemented", "Partially Implemented")]
	return {"assessment": doc.name, "framework": doc.framework, "compliance_pct": doc.compliance_pct, "gaps": gaps}


@tool("list_overdue", "Everything overdue: actions, findings, evidence requests, vulnerabilities, DSRs.")
def list_overdue():
	out = {}
	for dt in ("GRC Action", "GRC Finding", "GRC Evidence Request", "GRC Vulnerability", "GRC Data Subject Request"):
		title = frappe.get_meta(dt).title_field or "name"
		out[dt] = frappe.get_list(dt, filters={"is_overdue": 1}, fields=["name", title, "due_date"], limit=50)
	return out


# ── Write tools (two-step) ─────────────────────────────────────────────────

@tool("propose_risk_update", "Propose changes to a risk. Returns a diff and token; nothing is saved yet.",
	{"name": {"type": "string"}, "changes": {"type": "object"}}, ["name", "changes"], writes=True)
def propose_risk_update(name, changes):
	doc = frappe.get_doc("GRC Risk", name)
	doc.check_permission("write")
	bad = set(changes) - RISK_EDITABLE
	if bad:
		frappe.throw(_("These fields cannot be changed through the agent: {0}").format(", ".join(sorted(bad))))
	diff = [{"field": k, "old": doc.get(k), "new": v} for k, v in changes.items() if doc.get(k) != v]
	return _propose("risk_update", {"name": name, "changes": changes}, diff, _("Update risk {0}").format(name))


@tool("propose_finding", "Propose a new finding. Returns a preview and token; nothing is saved yet.",
	{"title": {"type": "string"}, "severity": {"type": "string", "enum": ["Critical", "High", "Medium", "Low", "Observation"]},
	 "condition": {"type": "string"}, "requirement": {"type": "string"}, "control": {"type": "string"},
	 "finding_owner": {"type": "string"}}, ["title", "severity"], writes=True)
def propose_finding(title, severity, condition=None, requirement=None, control=None, finding_owner=None):
	frappe.has_permission("GRC Finding", "create", throw=True)
	payload = {"title": title, "severity": severity, "condition": condition, "requirement": requirement,
		"control": control, "finding_owner": finding_owner, "source_type": "Self-Identified"}
	diff = [{"field": k, "old": None, "new": v} for k, v in payload.items() if v]
	return _propose("finding", payload, diff, _("Create finding: {0}").format(title))


@tool("run_check", "Run an automated control check now and return its result.",
	{"check": {"type": "string"}}, ["check"], writes=True)
def run_check(check):
	from alphax_grc_suite.monitoring.runner import run_now
	return run_now(check)


@tool("apply_proposal", "Apply a previously previewed change after the user approved it.",
	{"token": {"type": "string"}}, ["token"], writes=True)
def apply_proposal(token):
	key = f"grc_proposal:{token}"
	p = frappe.cache.get_value(key, expires=True)
	if not p:
		frappe.throw(_("Proposal expired or unknown. Preview the change again."))
	if p["user"] != frappe.session.user:
		frappe.throw(_("This proposal belongs to another user."), frappe.PermissionError)
	frappe.cache.delete_value(key)
	if p["kind"] == "risk_update":
		doc = frappe.get_doc("GRC Risk", p["payload"]["name"])
		doc.update(p["payload"]["changes"])
		doc.save()
		doc.add_comment("Info", _("Updated via AI assistant after user confirmation."))
		return {"applied": True, "doctype": "GRC Risk", "name": doc.name}
	if p["kind"] == "finding":
		doc = frappe.get_doc({"doctype": "GRC Finding", **p["payload"]}).insert()
		return {"applied": True, "doctype": "GRC Finding", "name": doc.name}
	frappe.throw(_("Unsupported proposal type."))


# ── v1.1 tools ─────────────────────────────────────────────────────────────

@tool("simulate_remediation", "What-if: risk reduction and readiness gain from fixing a set of findings. "
	"Use a scenario (free_quick_wins, under_5k, under_25k, top_5) or a list of finding names; omit both to compare all scenarios.",
	{"scenario": {"type": "string"}, "findings": {"type": "array", "items": {"type": "string"}}})
def simulate_remediation(scenario=None, findings=None):
	from alphax_grc_suite.api.simulator import simulate
	return simulate(scenario=scenario, findings=findings)


@tool("verify_ledger", "Check the tamper-evident decision ledger hash chain.")
def verify_ledger():
	from alphax_grc_suite.utils.ledger import verify_chain
	return verify_chain()


@tool("compliance_calendar", "Everything due in the next N days: obligations, control tests, policy and risk reviews, "
	"evidence expiry, vendor reassessments, acceptance and exception expiry.", {"days": {"type": "integer"}})
def compliance_calendar(days=90):
	from alphax_grc_suite.grc_compliance.report.grc_compliance_calendar.grc_compliance_calendar import collect
	return collect(days=cint(days) or 90)


@tool("cvss_score", "Calculate a CVSS 3.1 base score and severity from a vector string.",
	{"vector": {"type": "string"}}, ["vector"])
def cvss_score(vector):
	from alphax_grc_suite.utils.cvss import base_score, severity
	s = base_score(vector)
	return {"score": s, "severity": severity(s)}


@tool("pre_review_evidence", "Run the advisory evidence pre-review (duplicate file, dates, and AI review when enabled).",
	{"evidence": {"type": "string"}}, ["evidence"], writes=True)
def pre_review_evidence(evidence):
	from alphax_grc_suite.api.evidence_review import run_pre_review
	return run_pre_review(evidence)


# ── v1.3 tools ─────────────────────────────────────────────────────────────

@tool("search_answer_library", "Find approved answers for a customer security question (matching by meaning, EN/AR).",
	{"question": {"type": "string"}, "top": {"type": "integer"}}, ["question"])
def search_answer_library(question, top=3):
	if "alphax_trust" not in frappe.get_installed_apps():
		return {"error": "AlphaX Trust is not installed on this site."}
	from alphax_trust.api.library import search

	return search(question, top=cint(top) or 3)


@tool("ingest_status", "Recent evidence ingest runs from external collectors, with unmapped control IDs.", {"limit": {"type": "integer"}})
def ingest_status(limit=20):
	return frappe.get_list("GRC Ingest Log", fields=["source", "run_id", "received_on", "status", "resource_id", "evaluations",
		"mapped", "unmapped", "unmapped_ids"], order_by="creation desc", limit=min(cint(limit) or 20, 100))
