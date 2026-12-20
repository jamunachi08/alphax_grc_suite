"""Data for the GRC Cockpit page, management reviews and the readiness score."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, flt, getdate, nowdate

from alphax_grc_suite.utils.permissions import has_app_permission
from alphax_grc_suite.utils.scoring import OPEN_ACTION, OPEN_FINDING, settings

FINDING_WEIGHT = {"Critical": 4, "High": 2, "Medium": 1, "Low": 0.25, "Observation": 0}


def _guard():
	if not has_app_permission():
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist()
def cockpit_data(company=None):
	_guard()
	return {
		"brand": settings().brand_name,
		"version": __import__("alphax_grc_suite").__version__,
		"kpis": kpis(company),
		"heatmap": {"inherent": heatmap("inherent", company), "residual": heatmap("residual", company)},
		"readiness": readiness_all(),
		"top_risks": top_risks(company),
		"checks": check_status(),
		"incidents": open_incidents(),
		"trend": frappe.get_all("GRC Posture Snapshot", fields=["snapshot_date", "exposure_index", "high_risks",
			"avg_readiness", "total_ale"], order_by="snapshot_date desc", limit=90)[::-1],
		"quantified": quantified(),
		"overview": overview(),
		"my_acknowledgements": frappe.db.count("GRC Policy Acknowledgement",
			{"user": frappe.session.user, "status": "Pending"}),
	}


def _risk_filters(company):
	f = {"status": ("!=", "Closed")}
	if company:
		f["company"] = company
	return f


def kpis(company=None):
	today = nowdate()
	rf = _risk_filters(company)
	ctl = frappe.get_all("GRC Control", filters={"status": ("not in", ("Retired",))}, pluck="effectiveness_pct")
	return {
		"open_risks": frappe.db.count("GRC Risk", rf),
		"high_risks": frappe.db.count("GRC Risk", dict(rf, residual_rating=("in", ("High", "Critical")))),
		"outside_appetite": frappe.db.count("GRC Risk", dict(rf, within_appetite=0, residual_score=(">", 0))),
		"open_findings": frappe.db.count("GRC Finding", {"status": ("in", OPEN_FINDING)}),
		"overdue_findings": frappe.db.count("GRC Finding", {"status": ("in", OPEN_FINDING), "due_date": ("<", today)}),
		"overdue_actions": frappe.db.count("GRC Action", {"status": ("in", OPEN_ACTION), "due_date": ("<", today)}),
		"immediate_findings": frappe.db.count("GRC Finding", {"status": ("in", OPEN_FINDING), "priority_band": "Immediate"}),
		"exposure_index": int(sum(frappe.get_all("GRC Finding", filters={"status": ("in", OPEN_FINDING)}, pluck="priority_score") or [0])),
		"obligations_due_30d": frappe.db.count("GRC Recurring Obligation", {"active": 1, "next_due": ("<=", add_days(today, 30))}),
		"controls": len(ctl),
		"control_effectiveness": round(sum(flt(x) for x in ctl) / len(ctl), 1) if ctl else 0,
		"evidence_expiring": frappe.db.count("GRC Evidence", {"status": ("in", ("Expiring", "Expired"))}),
		"checks_failing": frappe.db.count("GRC Check", {"enabled": 1, "last_status": ("in", ("Fail", "Error"))}),
		"open_incidents": frappe.db.count("GRC Incident", {"status": ("!=", "Closed")}),
		"dsr_due_7d": frappe.db.count("GRC Data Subject Request", {
			"status": ("not in", ("Completed", "Rejected")), "due_date": ("<=", add_days(today, 7))}),
		"vendors_high": frappe.db.count("GRC Third Party", {"risk_tier": ("in", ("High", "Critical")),
			"status": ("!=", "Offboarded")}),
		"ai_systems_high": frappe.db.count("GRC AI System", {"risk_class": ("in", ("High", "Prohibited")),
			"status": ("!=", "Retired")}),
	}


MANAGER_ROLES = {"GRC Manager", "Chief Audit Executive", "Audit Manager", "System Manager"}


def overview():
	"""Figures for the overview band at the top of the Cockpit (same layout as the product website)."""
	today = getdate(nowdate())
	year_ago = add_days(today, -365)
	tested = frappe.db.sql_list("""select distinct control from `tabGRC Control Test`
		where docstatus=1 and ifnull(test_date, period_to) >= %s""", year_ago)
	return {
		"open_audit_findings": frappe.db.count("GRC Finding",
			{"status": ("in", OPEN_FINDING), "engagement": ("is", "set")}),
		"controls_tested": len(tested),
		"monitoring": monitoring_series(today),
		"ai_draft": ai_draft(),
		"assurance": assurance(),
	}


def assurance():
	"""2.6 figures: quality-scan errors, P1 vulnerabilities, ATT&CK coverage, requirements waiting for the user."""
	out = {}
	try:
		from alphax_grc_suite.api.quality import run_scan

		issues, _f = run_scan(severity="Error")
		out["quality_errors"] = len(issues)
	except Exception:
		frappe.log_error(title="Cockpit quality figure failed")
	try:
		out["p1_vulns"] = len(frappe.get_list("GRC Vulnerability", filters={"status": ("in", ("Open", "In Remediation")),
			"priority": ("like", "P1%")}, pluck="name", limit_page_length=1000))
	except Exception:
		pass
	try:
		if frappe.db.count("GRC ATTACK Technique"):
			from alphax_grc_suite.api.threat_intel import coverage

			parents = [c for c in coverage().values() if not c["sub"]]
			out["attack_coverage"] = round(sum(1 for c in parents if c["level"]) * 100.0 / len(parents), 1) if parents else 0
	except Exception:
		frappe.log_error(title="Cockpit ATT&CK figure failed")
	try:
		closed = ("Closed", "Closed - Not Applicable")
		out["rcm_open"] = len(frappe.get_list("GRC Compliance Requirement", filters={"stage": ("not in", closed)}, pluck="name", limit_page_length=5000))
		out["rcm_overdue"] = len(frappe.get_list("GRC Compliance Requirement", filters={"stage": ("not in", closed), "is_overdue": 1}, pluck="name", limit_page_length=5000))
		out["rcm_my_signoffs"] = frappe.db.sql("""select count(*) from `tabGRC Compliance Signoff` s join `tabGRC Compliance Requirement` r
			on r.name = s.parent where s.approver = %s and s.decision = 'Pending' and r.stage in ('Validation', 'Approval')""", frappe.session.user)[0][0]
		out["rcm_submissions"] = len(frappe.get_list("GRC Regulatory Submission", filters={"status": "Planned", "due_date": ("<=", add_days(nowdate(), 30))},
			pluck="name", limit_page_length=5000))
	except Exception:
		frappe.log_error(title="Cockpit regulatory change figures failed")
	try:
		out["con_failing"] = frappe.db.count("GRC Connector Test", {"last_status": ["in", ["Fail", "Error"]], "enabled": 1})
		out["agent_pending"] = int(frappe.db.sql("""select coalesce(sum(pending_approvals), 0) from `tabGRC Agent Run` where status = 'Approvals Pending'""")[0][0])
		out["res_open"] = len(frappe.get_list("GRC Board Resolution", filters={"status": "Open for Voting"}, pluck="name", limit_page_length=500))
		out["reg_new"] = frappe.db.count("GRC Regulatory Source Item", {"regulatory_change": ["is", "set"], "first_seen": [">=", add_days(nowdate(), -30)]})
	except Exception:
		frappe.log_error(title="Cockpit automation figures failed")
	out["my_requirements"] = frappe.db.count("GRC Assessment Item", {"assigned_to": frappe.session.user, "answered_on": ("is", "not set"),
		"parenttype": "GRC Assessment"})
	return out


def monitoring_series(today=None, weeks=12):
	"""Records tested and exceptions found per week: submitted control tests plus audit analytics runs."""
	today = getdate(today or nowdate())
	start = add_days(today, -7 * weeks + 1)
	buckets = [{"week": str(add_days(start, 7 * i)), "tested": 0, "exceptions": 0} for i in range(weeks)]

	def put(day, tested, exc):
		if not day:
			return
		i = (getdate(day) - start).days // 7
		if 0 <= i < weeks:
			buckets[i]["tested"] += cint(tested)
			buckets[i]["exceptions"] += cint(exc)

	for t in frappe.db.sql("""select ifnull(test_date, period_to) d, sample_size, exceptions from `tabGRC Control Test`
			where docstatus=1 and ifnull(test_date, period_to) >= %s""", start, as_dict=True):
		put(t.d, t.sample_size, t.exceptions)
	for a in frappe.get_all("GRC Audit Analytic", filters={"last_run_on": (">=", start)},
			fields=["last_run_on", "population_count", "exception_count"]):
		put(a.last_run_on, a.population_count, a.exception_count)
	return buckets


def ai_draft():
	"""Newest AI output still waiting for a human decision. Managers see everyone's; others see their own."""
	filters = {"status": "Success", "review_status": "Draft"}
	if not set(frappe.get_roles()) & MANAGER_ROLES:
		filters["user"] = frappe.session.user
	rows = frappe.get_list("GRC AI Invocation", filters=filters, order_by="creation desc", limit_page_length=1,
		fields=["name", "skill", "reference_doctype", "reference_name", "parsed", "response", "creation"])
	if not rows:
		return {"pending": 0}
	r = rows[0]
	return {
		"pending": len(frappe.get_list("GRC AI Invocation", filters=filters, pluck="name", limit_page_length=100)),
		"name": r.name, "skill": r.skill, "reference_doctype": r.reference_doctype,
		"reference_name": r.reference_name, "text": _draft_text(r),
	}


def _draft_text(r):
	data = None
	try:
		data = frappe.parse_json(r.parsed) if r.parsed else None
	except Exception:
		data = None
	if isinstance(data, dict):
		for key in ("observation", "summary", "title", "condition", "recommendation", "answer", "text"):
			if data.get(key) and isinstance(data.get(key), str):
				return data[key][:220]
		for v in data.values():
			if isinstance(v, str) and v.strip():
				return v[:220]
	return frappe.utils.strip_html(r.response or "").strip()[:220]


def quantified():
	rows = frappe.get_all("GRC Loss Scenario", fields=["name", "scenario_name", "risk", "ale_mean", "ale_p90", "rosi"],
		order_by="ale_mean desc")
	return {"total_ale": sum(r.ale_mean or 0 for r in rows), "total_p90": sum(r.ale_p90 or 0 for r in rows),
		"top": rows[:5], "count": len(rows)}


def heatmap(kind="residual", company=None):
	lf, imf = (("inherent_likelihood", "inherent_impact") if kind == "inherent"
		else ("residual_likelihood", "residual_impact"))
	levels_l = frappe.get_all("GRC Likelihood Level", fields=["name", "level", "title"], order_by="level asc")
	levels_i = frappe.get_all("GRC Impact Level", fields=["name", "level", "title"], order_by="level asc")
	rows = frappe.get_all("GRC Risk", filters=_risk_filters(company), fields=["name", "title", lf, imf])
	lmap = {l.name: l.level for l in levels_l}
	imap = {i.name: i.level for i in levels_i}
	cells = {}
	for r in rows:
		key = f"{lmap.get(r.get(lf), 0)}x{imap.get(r.get(imf), 0)}"
		cells.setdefault(key, []).append({"name": r.name, "title": r.title})
	s = settings()
	return {
		"likelihood": levels_l, "impact": levels_i, "cells": cells,
		"bands": {"medium": cint(s.medium_from), "high": cint(s.high_from), "critical": cint(s.critical_from)},
		"appetite": cint(s.risk_appetite_score),
	}


def top_risks(company=None, limit=10):
	return frappe.get_all("GRC Risk", filters=_risk_filters(company),
		fields=["name", "title", "risk_owner", "inherent_score", "residual_score", "residual_rating",
			"within_appetite", "treatment", "next_review_date"],
		order_by="residual_score desc, inherent_score desc", limit=limit)


def check_status():
	order = {"Fail": 0, "Error": 1, "Not Run": 2, "Skipped": 3, "Pass": 4}
	sev = {"Critical": 0, "High": 1, "Medium": 2, "Low": 3}
	rows = frappe.get_all("GRC Check", filters={"enabled": 1},
		fields=["name", "title", "last_status", "last_violations", "last_run_on", "severity"])
	rows.sort(key=lambda r: (order.get(r.last_status, 2), sev.get(r.severity, 2), r.name))
	return rows[:12]


def open_incidents():
	return frappe.get_all("GRC Incident", filters={"status": ("!=", "Closed")},
		fields=["name", "title", "severity", "status", "notify_deadline", "sdaia_notified_on", "deadline_breached"],
		order_by="detected_on desc", limit=8)


# ── Readiness score ───────────────────────────────────────────────────────

@frappe.whitelist()
def readiness(framework):
	_guard()
	return _readiness(framework)


def readiness_all():
	out = []
	for fw in frappe.get_all("GRC Framework", filters={"is_active": 1}, fields=["name", "title"], order_by="name"):
		r = _readiness(fw.name)
		r["title"] = fw.title
		out.append(r)
	return out


def _readiness(framework, exclude=None):
	"""0-100 composite: assessment compliance, evidence currency on mapped controls,
	open findings pressure and policy health. Weights come from GRC Settings."""
	s = settings()
	asm = frappe.get_all("GRC Assessment", filters={"framework": framework, "status": ("!=", "Planned")},
		fields=["name", "compliance_pct", "status", "modified"], order_by="modified desc", limit=1)
	assessment = flt(asm[0].compliance_pct) if asm else 0

	controls = frappe.db.sql_list(
		"""select distinct parent from `tabGRC Control Mapping` where framework=%s and parenttype='GRC Control'""",
		framework)
	if controls:
		with_ev = frappe.db.sql_list(
			"""select distinct control from `tabGRC Evidence` where control in %(c)s
			and status in ('Valid','Expiring') and review_status!='Rejected'""", {"c": controls})
		evidence = len(with_ev) * 100.0 / len(controls)
	else:
		evidence = 0

	reqs = frappe.db.count("GRC Requirement", {"framework": framework, "is_group": 0}) or 1
	pressure = 0.0
	for f in frappe.get_all("GRC Finding", filters={"framework": framework, "status": ("in", OPEN_FINDING)},
			fields=["name", "severity", "due_date"]):
		if exclude and f.name in exclude:
			continue
		w = FINDING_WEIGHT.get(f.severity, 1)
		if f.due_date and getdate(f.due_date) < getdate():
			w *= 1.5
		pressure += w
	# smooth decay: no findings = 100; pressure equal to half the requirement count = 50
	findings = 100.0 * reqs / (reqs + 2.0 * pressure)

	pol = frappe.get_all("GRC Policy", filters={"status": "Published"}, fields=["next_review_date"])
	policies = (sum(1 for p in pol if not p.next_review_date or getdate(p.next_review_date) >= getdate())
		* 100.0 / len(pol)) if pol else 0

	score = (assessment * flt(s.w_assessment) + evidence * flt(s.w_evidence) + findings * flt(s.w_findings)
		+ policies * flt(s.w_policies)) / 100.0
	return {
		"framework": framework, "score": round(score, 1),
		"parts": {"assessment": round(assessment, 1), "evidence": round(evidence, 1),
			"findings": round(findings, 1), "policies": round(policies, 1)},
		"assessment": asm[0].name if asm else None, "mapped_controls": len(controls),
	}


def management_review_inputs():
	"""ISO 27001 clause 9.3 inputs, collected in one snapshot."""
	since = add_days(nowdate(), -365)
	return {
		"kpis": kpis(),
		"readiness": readiness_all(),
		"top_risks": top_risks(limit=10),
		"incidents_12m": frappe.db.count("GRC Incident", {"detected_on": (">=", since)}),
		"breaches_12m": frappe.db.count("GRC Incident", {"detected_on": (">=", since), "personal_data_involved": 1}),
		"audits_12m": frappe.get_all("GRC Audit Engagement", filters={"modified": (">=", since)},
			fields=["name", "title", "status", "opinion", "open_findings"]),
		"checks": check_status(),
		"kri_red": frappe.get_all("GRC KRI", filters={"current_status": "Red"}, fields=["name", "kri_name", "current_value"]),
	}
