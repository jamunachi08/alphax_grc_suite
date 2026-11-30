"""Shared scoring rules for AlphaX GRC Suite.

Every number shown in the cockpit is computed here so the rules live in one
place and can be explained to an auditor line by line.
"""

import math

import frappe
from frappe.utils import add_days, cint, flt, getdate, nowdate

SEVERITY_ORDER = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1, "Observation": 0}
OPEN_ACTION = ("Open", "In Progress", "Pending Verification")
OPEN_FINDING = ("Open", "Action Planned", "In Remediation", "Pending Validation")

_DEFAULTS = {
	"medium_from": 5, "high_from": 10, "critical_from": 17, "risk_appetite_score": 9,
	"default_review_months": 6, "eff_effective": 100, "eff_partial": 50, "eff_not_assessed": 0,
	"max_reduction": 80, "sla_critical": 7, "sla_high": 30, "sla_medium": 90, "sla_low": 180,
	"dsr_days": 30, "breach_notify_hours": 72, "evidence_warn_days": 30, "policy_review_months": 12,
	"w_assessment": 50, "w_evidence": 20, "w_findings": 15, "w_policies": 15,
	"ai_max_asr": 5, "ai_max_frr": 15, "enable_notifications": 1, "digest_recipients_role": "GRC Manager",
	"risk_tolerance_score": 16, "escalation_role": "GRC Manager", "review_days_critical": 30, "review_days_high": 30,
	"review_days_medium": 90, "review_days_low": 180,
}


def settings():
	"""Return GRC Settings as a frappe._dict with safe defaults for unset values."""
	cached = getattr(frappe.local, "_grc_settings", None)
	if cached is not None:
		return cached
	out = frappe._dict(_DEFAULTS)
	try:
		doc = frappe.get_cached_doc("GRC Settings")
		for key in _DEFAULTS:
			val = doc.get(key)
			if val not in (None, ""):
				out[key] = val
		out.company = doc.get("company")
		out.brand_name = doc.get("brand_name") or "AlphaX GRC"
	except Exception:
		out.brand_name = "AlphaX GRC"
	frappe.local._grc_settings = out
	return out


def clear_settings_cache():
	if hasattr(frappe.local, "_grc_settings"):
		del frappe.local._grc_settings


# ── Ratings ─────────────────────────────────────────────────────────────

def rating_for(score):
	s = settings()
	score = cint(score)
	if score >= cint(s.critical_from):
		return "Critical"
	if score >= cint(s.high_from):
		return "High"
	if score >= cint(s.medium_from):
		return "Medium"
	return "Low"


def level_value(doctype, name):
	if not name:
		return 0
	return cint(frappe.get_cached_value(doctype, name, "level"))


def level_name(doctype, value):
	value = max(1, cint(value))
	name = frappe.db.get_value(doctype, {"level": value}, "name")
	if not name:
		rows = frappe.get_all(doctype, fields=["name", "level"], order_by="level asc")
		if not rows:
			return None
		name = min(rows, key=lambda r: abs(cint(r.level) - value)).name
	return name


# ── Control effectiveness ─────────────────────────────────────────────────

def effectiveness_weight(label):
	s = settings()
	return {
		"Effective": flt(s.eff_effective),
		"Partially Effective": flt(s.eff_partial),
		"Ineffective": 0.0,
		"Not Assessed": flt(s.eff_not_assessed),
	}.get(label or "Not Assessed", 0.0)


def control_effectiveness(design, operating, status=None):
	"""Design gates operating: a badly designed control cannot operate well.
	Retired/Draft controls contribute nothing."""
	if status in ("Draft", "Retired"):
		return 0.0
	d = effectiveness_weight(design)
	o = effectiveness_weight(operating)
	if (operating or "Not Assessed") == "Not Assessed" and (design == "Effective"):
		# designed well but untested: give half credit of the design
		return round(d * 0.5, 1)
	return round(d * o / 100.0, 1)


# ── Residual risk ─────────────────────────────────────────────────────────

def compute_residual(inherent_l, inherent_i, controls):
	"""controls: iterable of (control_type, effectiveness_pct).

	Preventive/Directive controls reduce likelihood; Detective/Corrective
	controls reduce impact. The strongest control of each family counts in
	full and the rest add diminishing value (1 - prod(1 - e)). The total
	reduction is capped by `max_reduction` so residual never drops to zero
	without an explicit override.
	"""
	s = settings()
	cap = flt(s.max_reduction) / 100.0

	def combined(values):
		rest = 1.0
		for v in values:
			rest *= 1 - max(0.0, min(1.0, flt(v) / 100.0))
		return min(cap, 1 - rest)

	prev = [e for t, e in controls if t in ("Preventive", "Directive")]
	resp = [e for t, e in controls if t in ("Detective", "Corrective")]
	p, r = combined(prev), combined(resp)
	res_l = max(1, int(math.ceil(inherent_l - (inherent_l - 1) * p - 1e-9)))
	res_i = max(1, int(math.ceil(inherent_i - (inherent_i - 1) * r - 1e-9)))
	return res_l, res_i, round(p * 100, 1), round(r * 100, 1)


# ── SLA helpers ────────────────────────────────────────────────────────────

def sla_due(severity, start=None):
	s = settings()
	days = {"Critical": s.sla_critical, "High": s.sla_high, "Medium": s.sla_medium,
			"Low": s.sla_low, "Observation": s.sla_low}.get(severity or "Medium", s.sla_medium)
	return add_days(getdate(start or nowdate()), cint(days))


# ── Cross-document refreshes (doc_events) ─────────────────────────────────

def propagate_control_effectiveness(doc, method=None):
	"""When a control's effectiveness changes, re-evaluate every risk using it."""
	if not doc.has_value_changed("effectiveness_pct") and not doc.has_value_changed("control_type") \
			and not doc.has_value_changed("status"):
		return
	risks = frappe.get_all("GRC Risk Control", filters={"control": doc.name, "parenttype": "GRC Risk"},
		pluck="parent", distinct=True)
	for name in set(risks):
		risk = frappe.get_doc("GRC Risk", name)
		risk.flags.ignore_permissions = True
		risk.save()


def refresh_action_parent(doc, method=None):
	if not doc.reference_doctype or not doc.reference_name:
		return
	if doc.reference_doctype not in ("GRC Risk", "GRC Finding"):
		return
	if not frappe.db.exists(doc.reference_doctype, doc.reference_name):
		return
	count = frappe.db.count("GRC Action", {
		"reference_doctype": doc.reference_doctype, "reference_name": doc.reference_name,
		"status": ("in", OPEN_ACTION), "name": ("!=", doc.name if method == "on_trash" else ""),
	})
	frappe.db.set_value(doc.reference_doctype, doc.reference_name, "open_actions", count, update_modified=False)
	if doc.reference_doctype == "GRC Finding" and count == 0 and doc.status == "Closed":
		status = frappe.db.get_value("GRC Finding", doc.reference_name, "status")
		if status in ("Action Planned", "In Remediation"):
			frappe.db.set_value("GRC Finding", doc.reference_name, "status", "Pending Validation")


def refresh_finding_parent(doc, method=None):
	if doc.source_doctype == "GRC Audit Engagement" and doc.source_name:
		update_engagement_counts(doc.source_name)


def update_engagement_counts(engagement):
	if not frappe.db.exists("GRC Audit Engagement", engagement):
		return
	base = {"source_doctype": "GRC Audit Engagement", "source_name": engagement}
	total = frappe.db.count("GRC Finding", base)
	open_ = frappe.db.count("GRC Finding", dict(base, status=("in", OPEN_FINDING)))
	frappe.db.set_value("GRC Audit Engagement", engagement, {"finding_count": total, "open_findings": open_},
		update_modified=False)


def review_days(rating):
	"""Days until the next review for a residual rating (v1.5 cadence), or None to fall back to the month cycle."""
	if not rating:
		return None
	return cint(settings().get(f"review_days_{rating.lower()}")) or None
