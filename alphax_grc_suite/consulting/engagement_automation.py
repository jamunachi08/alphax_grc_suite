# Copyright (c) 2026, Neotec Integrated Solutions
"""Engagement automation for consulting delivery.

1. auto_create_assessments(engagement)  - when frameworks in scope change, prepare one
   GRC Assessment per framework for the engagement's client (loaded with every requirement).
2. on_finding_update(finding)            - when a client finding opens, generate a starter set of
   Implementation Tasks (idempotent).
3. recommend_phase_advance(engagement)   - deterministic blockers check, optionally enriched by the AI gateway.
"""

import frappe
from frappe import _
from frappe.utils import add_days, today

_ALIASES = {
	"NCA ECC-2:2024": "NCA-ECC-2", "NCA ECC": "NCA-ECC-2", "ISO 27001": "ISO-27001-2022", "ISO 27001:2022": "ISO-27001-2022",
	"NIST CSF 2.0": "NIST-CSF-2.0", "PDPL": "KSA-PDPL", "SDAIA PDPL": "KSA-PDPL", "ISO 22301": "ISO-22301-2019",
	"ISO 42001": "ISO-42001-2023", "GDPR": "EU-GDPR", "SAMA CSF": "SAMA-CSF-1.0", "SOC 2": "SOC2-TSC-2017",
}


def _resolve_framework(label):
	label = (label or "").strip()
	if not label:
		return None
	for candidate in (label, _ALIASES.get(label)):
		if candidate and frappe.db.exists("GRC Framework", candidate):
			return candidate
	return frappe.db.get_value("GRC Framework", {"title": ["like", f"%{label}%"]})


def auto_create_assessments(engagement):
	"""Create a GRC Assessment per in-scope framework for the client. Idempotent."""
	if not engagement or not engagement.client or not engagement.frameworks_in_scope:
		return {}
	results = {}
	for label in [f.strip() for f in engagement.frameworks_in_scope.split(",") if f.strip()]:
		fw = _resolve_framework(label)
		if not fw:
			results[label] = _("framework not in library")
			continue
		existing = frappe.db.get_value("GRC Assessment", {"client": engagement.client, "framework": fw})
		if existing:
			results[label] = _("already prepared ({0})").format(existing)
			continue
		doc = frappe.get_doc({
			"doctype": "GRC Assessment", "title": f"{engagement.client} - {fw}"[:140], "framework": fw,
			"client": engagement.client, "assessment_type": "Self-Assessment", "status": "Planned",
			"start_date": today(),
		})
		doc.flags.ignore_permissions = True
		doc.insert()
		try:
			doc.load_requirements(prefill=1)
		except Exception:
			frappe.log_error(title=f"Assessment requirement load failed: {doc.name}")
		results[label] = _("prepared {0}").format(doc.name)
	return results


_DEFAULT_TASKS = [
	("Confirm root cause with the process owner", "GRC Team", 7, "High"),
	("Draft or update the governing policy / procedure", "GRC Team", 21, "Medium"),
	("Implement the corrective control", "IT Team", 45, "High"),
	("Collect closure evidence", "GRC Team", 55, "Medium"),
]


def on_finding_update(doc, method=None):
	"""Starter implementation tasks for client findings (consulting mode only)."""
	try:
		if not doc.get("client") or doc.status not in ("Open", "Action Planned"):
			return
		if frappe.db.count("GRC Implementation Task", {"linked_finding": doc.name}):
			return
		engagement = frappe.db.get_value("GRC Engagement", {"client": doc.client, "engagement_status": "Active"})
		for title, team, offset, priority in _DEFAULT_TASKS:
			task = frappe.get_doc({
				"doctype": "GRC Implementation Task", "task_title": f"{title} ({doc.name})"[:140],
				"engagement": engagement, "client": doc.client, "linked_finding": doc.name,
				"responsible_team": team, "priority": priority, "status": "Pending",
				"due_date": add_days(today(), offset),
				"task_description": _("Generated from finding {0}: {1}").format(doc.name, doc.title or ""),
			})
			task.flags.ignore_permissions = True
			task.flags.ignore_mandatory = True
			task.insert()
	except Exception:
		frappe.log_error(title=f"Implementation task generation failed: {doc.name}")


@frappe.whitelist()
def recommend_phase_advance(engagement_name):
	frappe.has_permission("GRC Engagement", "read", engagement_name, throw=True)
	eng = frappe.get_doc("GRC Engagement", engagement_name)
	blockers = eng.get_blockers()
	out = {"engagement": eng.name, "current_phase": eng.current_phase_number or 0,
		"current_phase_label": eng.current_phase_label or "", "next_phase": (eng.current_phase_number or 0) + 1,
		"blockers": blockers, "ai_used": False}
	if blockers:
		out.update(recommendation="hold", confidence=0.95,
			reasoning=_("{0} blocker(s) prevent the phase advance: {1}").format(len(blockers), "; ".join(blockers[:3])))
	elif eng.is_overdue:
		out.update(recommendation="review", confidence=0.7,
			reasoning=_("The phase has run {0} days, longer than planned. Check scope drift before advancing.").format(eng.days_in_current_phase))
	else:
		out.update(recommendation="advance", confidence=0.85, reasoning=_("No blockers and the phase is on schedule."))
	try:
		from alphax_grc_suite.ai import gateway

		if gateway.is_enabled():
			res = gateway.run_skill("engagement_phase_advice", {"engagement": eng.as_dict(no_default_fields=True),
				"blockers": blockers, "rule_based": out}, reference=("GRC Engagement", eng.name), client=eng.client)
			if isinstance(res.get("data"), dict):
				out["ai_opinion"] = res["data"]
				out["ai_used"] = True
				out["ai_invocation"] = res.get("invocation")
	except Exception:
		frappe.log_error(title="AI phase advice failed")
	return out
