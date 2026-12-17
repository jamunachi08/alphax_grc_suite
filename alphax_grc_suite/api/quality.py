# Copyright (c) 2026, Neotec Integrated Solutions
"""Quality Scan: rules that find gaps and contradictions in GRC records.

Each rule returns issues {rule, severity, area, doctype, name, title, message}. Severity is Error (the record says
something that cannot be true or blocks assurance), Warning (an auditor would challenge it) or Info (worth tidying).
Rules read through frappe.get_list, so a user only sees issues on records they can open. Queries are per rule, not
per record, so the scan stays fast on large registers."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, nowdate

from alphax_grc_suite.utils.permissions import has_app_permission

SEV_ORDER = {"Error": 0, "Warning": 1, "Info": 2}
CLOSED_RISK = ("Closed",)
ACTIVE_CONTROL = ("Implemented", "Operating")
OPEN_ACTION = ("Open", "In Progress", "Pending Verification")
STALE_EVIDENCE_DAYS = 365

RULES = []


def rule(code, area, severity, message):
	def wrap(fn):
		RULES.append({"code": code, "area": area, "severity": severity, "message": message, "fn": fn})
		return fn
	return wrap


def _gl(doctype, filters=None, fields=None, **kw):
	if not frappe.db.exists("DocType", doctype):
		return []
	return frappe.get_list(doctype, filters=filters or {}, fields=fields or ["name"], limit_page_length=0, **kw)


def _ids(rows, title_field):
	return [(r.name, r.get(title_field) or r.name) for r in rows]


# ── Risks ────────────────────────────────────────────────────────────────────
@rule("risk_no_owner", "Risk", "Warning", "Risk has no owner")
def _r1():
	return _ids(_gl("GRC Risk", {"status": ("not in", CLOSED_RISK), "risk_owner": ("is", "not set")}, ["name", "title"]), "title")


@rule("risk_not_assessed", "Risk", "Warning", "Risk has not been rated (no inherent likelihood or impact)")
def _r2():
	rows = _gl("GRC Risk", {"status": ("not in", CLOSED_RISK)}, ["name", "title", "inherent_likelihood", "inherent_impact"])
	return _ids([r for r in rows if not (r.inherent_likelihood and r.inherent_impact)], "title")


@rule("risk_residual_lowered_without_controls", "Risk", "Error", "Residual risk is lower than inherent but no control is linked")
def _r3():
	rows = _gl("GRC Risk", {"status": ("not in", CLOSED_RISK), "residual_score": (">", 0)}, ["name", "title", "inherent_score", "residual_score"])
	rows = [r for r in rows if cint(r.residual_score) < cint(r.inherent_score)]
	if not rows:
		return []
	with_controls = set(frappe.get_all("GRC Risk Control", filters={"parent": ("in", [r.name for r in rows]), "parenttype": "GRC Risk"},
		pluck="parent", distinct=True))
	return _ids([r for r in rows if r.name not in with_controls], "title")


@rule("risk_accepted_without_acceptance", "Risk", "Warning", "Treatment is Accept but no approved risk acceptance is attached")
def _r4():
	return _ids(_gl("GRC Risk", {"status": ("not in", CLOSED_RISK), "treatment": "Accept", "acceptance": ("is", "not set")}, ["name", "title"]), "title")


@rule("risk_mitigate_without_action", "Risk", "Warning", "Treatment is Mitigate, the risk is above appetite and no action is open")
def _r5():
	return _ids(_gl("GRC Risk", {"status": ("not in", CLOSED_RISK), "treatment": "Mitigate", "within_appetite": 0,
		"residual_score": (">", 0), "open_actions": 0}, ["name", "title"]), "title")


@rule("risk_review_overdue", "Risk", "Info", "Risk review date has passed")
def _r6():
	return _ids(_gl("GRC Risk", {"status": ("not in", CLOSED_RISK), "next_review_date": ("<", nowdate())}, ["name", "title"]), "title")


@rule("risk_above_tolerance_not_escalated", "Risk", "Error", "Risk is above tolerance and was never escalated")
def _r7():
	return _ids(_gl("GRC Risk", {"status": ("not in", CLOSED_RISK), "above_tolerance": 1, "escalated_on": ("is", "not set"),
		"acceptance": ("is", "not set")}, ["name", "title"]), "title")


# ── Controls ─────────────────────────────────────────────────────────────────
@rule("control_no_owner", "Control", "Warning", "Control has no owner")
def _c1():
	return _ids(_gl("GRC Control", {"status": ("in", ACTIVE_CONTROL), "control_owner": ("is", "not set")}, ["name", "title"]), "title")


@rule("control_active_no_evidence", "Control", "Warning", "Control is implemented or operating but has no current evidence")
def _c2():
	rows = _gl("GRC Control", {"status": ("in", ACTIVE_CONTROL)}, ["name", "title"])
	if not rows:
		return []
	have = set(frappe.get_all("GRC Evidence", filters={"control": ("in", [r.name for r in rows]), "status": ("in", ("Valid", "Expiring"))},
		pluck="control", distinct=True))
	return _ids([r for r in rows if r.name not in have], "title")


@rule("control_not_mapped", "Control", "Info", "Control is not mapped to any framework requirement")
def _c3():
	rows = _gl("GRC Control", {"status": ("!=", "Retired")}, ["name", "title"])
	if not rows:
		return []
	mapped = set(frappe.get_all("GRC Control Mapping", filters={"parenttype": "GRC Control", "parent": ("in", [r.name for r in rows])},
		pluck="parent", distinct=True))
	return _ids([r for r in rows if r.name not in mapped], "title")


@rule("key_control_never_tested", "Control", "Warning", "Key control has never been tested")
def _c4():
	return _ids(_gl("GRC Control", {"is_key_control": 1, "status": ("in", ACTIVE_CONTROL), "last_tested_on": ("is", "not set")},
		["name", "title"]), "title")


@rule("control_test_overdue", "Control", "Info", "Next control test date has passed")
def _c5():
	return _ids(_gl("GRC Control", {"status": ("in", ACTIVE_CONTROL), "next_test_due": ("<", nowdate())}, ["name", "title"]), "title")


@rule("control_effective_but_failing_check", "Control", "Error", "Control is rated effective but its last automated check failed")
def _c6():
	return _ids(_gl("GRC Control", {"operating_effectiveness": "Effective", "last_check_status": ("like", "Fail%")},
		["name", "title"]), "title")


# ── Assessments ──────────────────────────────────────────────────────────────
def _items(extra):
	assessments = _gl("GRC Assessment", {"status": ("in", ("In Progress", "Under Review", "Completed"))}, ["name", "title"])
	if not assessments:
		return [], {}
	titles = {a.name: a.title or a.name for a in assessments}
	rows = frappe.get_all("GRC Assessment Item", filters=dict({"parent": ("in", list(titles)), "parenttype": "GRC Assessment"}, **extra),
		fields=["name", "parent", "ref_id", "requirement_title", "status", "justification", "evidence_count", "mapped_controls", "finding",
			"audit_result"])
	return rows, titles


def _item_ids(rows, titles):
	return [(r.parent, f"{titles.get(r.parent, r.parent)} · {r.ref_id or ''} {r.requirement_title or ''}".strip()) for r in rows]


@rule("item_implemented_no_evidence", "Assessment", "Warning", "Requirement marked Implemented with no evidence")
def _a1():
	rows, t = _items({"status": "Implemented"})
	return _item_ids([r for r in rows if not cint(r.evidence_count)], t)


@rule("item_compliant_no_control", "Assessment", "Warning", "Requirement marked Implemented or Partially Implemented with no mapped control")
def _a2():
	rows, t = _items({"status": ("in", ("Implemented", "Partially Implemented"))})
	return _item_ids([r for r in rows if not (r.mapped_controls or "").strip()], t)


@rule("item_partial_no_explanation", "Assessment", "Warning", "Partially Implemented requirement has no justification or finding")
def _a3():
	rows, t = _items({"status": "Partially Implemented"})
	return _item_ids([r for r in rows if not (r.justification or "").strip() and not r.finding], t)


@rule("item_gap_no_finding", "Assessment", "Info", "Not Implemented requirement has no finding to track the gap")
def _a4():
	rows, t = _items({"status": "Not Implemented"})
	return _item_ids([r for r in rows if not r.finding], t)


@rule("item_nonconformity_no_finding", "Assessment", "Error", "Major or minor nonconformity recorded without a finding")
def _a5():
	rows, t = _items({"audit_result": ("in", ("Major Nonconformity", "Minor Nonconformity"))})
	return _item_ids([r for r in rows if not r.finding], t)


@rule("assessment_completed_unassessed", "Assessment", "Error", "Assessment is Completed but still has unassessed requirements")
def _a6():
	return _ids(_gl("GRC Assessment", {"status": "Completed", "not_assessed": (">", 0)}, ["name", "title"]), "title")


@rule("assessment_overdue", "Assessment", "Info", "Assessment end date has passed and it is still in progress")
def _a7():
	return _ids(_gl("GRC Assessment", {"status": ("in", ("Planned", "In Progress")), "end_date": ("<", nowdate())}, ["name", "title"]), "title")


# ── Evidence ─────────────────────────────────────────────────────────────────
@rule("evidence_empty", "Evidence", "Warning", "Evidence has no file and no link")
def _e1():
	rows = _gl("GRC Evidence", {"status": ("!=", "Rejected")}, ["name", "title", "attachment", "external_url"])
	return _ids([r for r in rows if not r.attachment and not r.external_url], "title")


@rule("evidence_expired_marked_valid", "Evidence", "Error", "Evidence validity date has passed but it is still marked Valid")
def _e2():
	return _ids(_gl("GRC Evidence", {"status": ("in", ("Valid", "Expiring")), "valid_until": ("<", nowdate())}, ["name", "title"]), "title")


@rule("evidence_stale", "Evidence", "Info", "Evidence was collected more than a year ago and has no expiry date")
def _e3():
	return _ids(_gl("GRC Evidence", {"status": "Valid", "valid_until": ("is", "not set"),
		"collected_on": ("<", add_days(nowdate(), -STALE_EVIDENCE_DAYS))}, ["name", "title"]), "title")


@rule("evidence_review_pending", "Evidence", "Info", "Evidence has waited more than 30 days for review")
def _e4():
	return _ids(_gl("GRC Evidence", {"review_status": "Pending Review", "creation": ("<", add_days(nowdate(), -30))}, ["name", "title"]), "title")


# ── Actions, acceptances, exceptions ─────────────────────────────────────────
@rule("action_no_due_date", "Action", "Warning", "Open action has no due date")
def _x1():
	return _ids(_gl("GRC Action", {"status": ("in", OPEN_ACTION), "due_date": ("is", "not set")}, ["name", "title"]), "title")


@rule("action_no_owner", "Action", "Warning", "Open action has no owner")
def _x2():
	return _ids(_gl("GRC Action", {"status": ("in", OPEN_ACTION), "action_owner": ("is", "not set")}, ["name", "title"]), "title")


@rule("action_overdue", "Action", "Info", "Action is past its due date")
def _x3():
	return _ids(_gl("GRC Action", {"status": ("in", OPEN_ACTION), "due_date": ("<", nowdate())}, ["name", "title"]), "title")


@rule("acceptance_expired", "Risk Acceptance", "Error", "Risk acceptance has expired but is still approved")
def _x4():
	return _ids(_gl("GRC Risk Acceptance", {"docstatus": 1, "status": "Approved", "valid_until": ("<", nowdate())}, ["name", "risk"]), "risk")


@rule("exception_expired_active", "Exception", "Error", "Exception has passed its end date but is still active")
def _x5():
	return _ids(_gl("GRC Exception", {"status": "Active", "valid_until": ("<", nowdate())}, ["name", "title"]), "title")


# ── Policies ─────────────────────────────────────────────────────────────────
@rule("policy_review_overdue", "Policy", "Warning", "Published policy is past its review date")
def _p1():
	return _ids(_gl("GRC Policy", {"status": "Published", "next_review_date": ("<", nowdate())}, ["name", "title"]), "title")


@rule("policy_no_owner", "Policy", "Warning", "Policy has no owner")
def _p2():
	return _ids(_gl("GRC Policy", {"status": ("not in", ("Retired",)), "policy_owner": ("is", "not set")}, ["name", "title"]), "title")


@rule("policy_no_controls", "Policy", "Info", "Published policy is not linked to any control")
def _p3():
	rows = _gl("GRC Policy", {"status": "Published"}, ["name", "title"])
	if not rows:
		return []
	linked = set(frappe.get_all("GRC Policy Control", filters={"parenttype": "GRC Policy", "parent": ("in", [r.name for r in rows])},
		pluck="parent", distinct=True))
	return _ids([r for r in rows if r.name not in linked], "title")


# ── Third parties ────────────────────────────────────────────────────────────
TP_ACTIVE = {"status": ("not in", ("Offboarded",))}


@rule("third_party_critical_never_assessed", "Third Party", "Error", "High or critical third party has never been assessed")
def _t1():
	return _ids(_gl("GRC Third Party", dict(TP_ACTIVE, criticality=("in", ("High", "Critical")), last_assessed_on=("is", "not set")),
		["name", "party_name"]), "party_name")


@rule("third_party_personal_data_no_dpa", "Third Party", "Error", "Third party processes personal data without a data processing agreement")
def _t2():
	return _ids(_gl("GRC Third Party", dict(TP_ACTIVE, data_access=("in", ("Personal Data", "Sensitive Personal Data")), has_dpa=0),
		["name", "party_name"]), "party_name")


@rule("third_party_contract_expired", "Third Party", "Warning", "Third party is active but its contract end date has passed")
def _t3():
	return _ids(_gl("GRC Third Party", dict(TP_ACTIVE, status="Active", contract_end=("<", nowdate())), ["name", "party_name"]), "party_name")


@rule("third_party_reassessment_overdue", "Third Party", "Warning", "Third-party reassessment is overdue")
def _t4():
	return _ids(_gl("GRC Third Party", dict(TP_ACTIVE, next_assessment_due=("<", nowdate())), ["name", "party_name"]), "party_name")


@rule("third_party_critical_no_audit_right", "Third Party", "Info", "Critical third party has no right-to-audit clause")
def _t5():
	return _ids(_gl("GRC Third Party", dict(TP_ACTIVE, criticality="Critical", right_to_audit=0), ["name", "party_name"]), "party_name")


@rule("material_outsourcing_not_notified", "Third Party", "Warning", "Material outsourcing contract with no regulator notification date")
def _t6():
	return _ids(_gl("GRC Third Party Contract", {"is_material": 1, "status": ("in", ("Active", "Expiring")),
		"regulator_notified_on": ("is", "not set")}, ["name", "contract_title"]), "contract_title")


@rule("outsourcing_no_exit_plan", "Third Party", "Warning", "Outsourcing of a high or critical service has no exit plan")
def _t7():
	return _ids(_gl("GRC Third Party Contract", {"is_outsourcing": 1, "exit_plan": 0, "service_criticality": ("in", ("High", "Critical")),
		"status": ("in", ("Active", "Expiring"))}, ["name", "contract_title"]), "contract_title")


# ── Vulnerabilities ──────────────────────────────────────────────────────────
VULN_OPEN = ("Open", "In Remediation")


@rule("vulnerability_known_exploited", "Vulnerability", "Error", "Open vulnerability is on the known-exploited list")
def _v1():
	return _ids(_gl("GRC Vulnerability", {"status": ("in", VULN_OPEN), "known_exploited": 1}, ["name", "title"]), "title")


@rule("vulnerability_overdue", "Vulnerability", "Warning", "Vulnerability is past its remediation date")
def _v2():
	return _ids(_gl("GRC Vulnerability", {"status": ("in", VULN_OPEN), "due_date": ("<", nowdate())}, ["name", "title"]), "title")


@rule("vulnerability_critical_no_asset", "Vulnerability", "Info", "Critical vulnerability is not linked to an asset")
def _v3():
	return _ids(_gl("GRC Vulnerability", {"status": ("in", VULN_OPEN), "severity": "Critical", "asset": ("is", "not set")}, ["name", "title"]), "title")


# ── Assets ───────────────────────────────────────────────────────────────────
@rule("asset_no_owner", "Asset", "Warning", "Active asset has no owner")
def _s1():
	return _ids(_gl("GRC Asset", {"status": "Active", "asset_owner": ("is", "not set")}, ["name", "asset_name"]), "asset_name")


@rule("asset_unclassified", "Asset", "Warning", "Active asset has no data classification")
def _s2():
	return _ids(_gl("GRC Asset", {"status": "Active", "classification": ("is", "not set")}, ["name", "asset_name"]), "asset_name")


@rule("asset_residency", "Asset", "Error", "Asset's classification requires in-Kingdom hosting but it is hosted outside")
def _s3():
	return _ids(_gl("GRC Asset", {"status": "Active", "residency_issue": 1}, ["name", "asset_name"]), "asset_name")


# ── Findings and privacy ─────────────────────────────────────────────────────
@rule("finding_no_action", "Finding", "Warning", "Open high or critical finding has no action")
def _f1():
	return _ids(_gl("GRC Finding", {"status": ("in", ("Open", "Action Planned", "In Remediation")), "severity": ("in", ("Critical", "High")),
		"open_actions": 0, "is_draft_observation": 0}, ["name", "title"]), "title")


@rule("finding_no_owner", "Finding", "Info", "Open finding has no owner")
def _f2():
	return _ids(_gl("GRC Finding", {"status": ("in", ("Open", "Action Planned", "In Remediation")), "finding_owner": ("is", "not set")},
		["name", "title"]), "title")


@rule("processing_dpia_missing", "Privacy", "Error", "Processing activity needs a DPIA that has not been started")
def _y1():
	return _ids(_gl("GRC Processing Activity", {"status": "Active", "dpia_required": 1, "dpia_status": ("in", ("Pending", "Not Required"))},
		["name", "activity_name"]), "activity_name")


@rule("processing_transfer_no_mechanism", "Privacy", "Error", "Cross-border transfer has no transfer mechanism")
def _y2():
	return _ids(_gl("GRC Processing Activity", {"status": "Active", "cross_border": 1, "transfer_mechanism": ("in", ("", "Not Applicable"))},
		["name", "activity_name"]), "activity_name")


@rule("objective_overdue", "Governance", "Warning", "Management-system objective is past its target date and not achieved")
def _g1():
	return _ids(_gl("GRC Security Objective", {"status": ("in", ("Planned", "On Track", "At Risk")), "target_date": ("<", nowdate())},
		["name", "objective"]), "objective")


@rule("raci_unapproved", "Governance", "Info", "Responsibility matrix is still a draft")
def _g2():
	return _ids(_gl("GRC Responsibility Matrix", {"status": "Draft"}, ["name", "title"]), "title")


# ── Runner ───────────────────────────────────────────────────────────────────
DOCTYPE_OF = {
	"Risk": "GRC Risk", "Control": "GRC Control", "Evidence": "GRC Evidence", "Action": "GRC Action", "Risk Acceptance": "GRC Risk Acceptance",
	"Exception": "GRC Exception", "Policy": "GRC Policy", "Vulnerability": "GRC Vulnerability", "Asset": "GRC Asset", "Finding": "GRC Finding",
	"Privacy": "GRC Processing Activity", "Assessment": "GRC Assessment",
}
DOCTYPE_BY_RULE = {"material_outsourcing_not_notified": "GRC Third Party Contract", "outsourcing_no_exit_plan": "GRC Third Party Contract",
	"objective_overdue": "GRC Security Objective", "raci_unapproved": "GRC Responsibility Matrix"}


def run_scan(area=None, severity=None):
	issues, failed = [], []
	for r in RULES:
		if (area and r["area"] != area) or (severity and r["severity"] != severity):
			continue
		dt = DOCTYPE_BY_RULE.get(r["code"]) or DOCTYPE_OF.get(r["area"]) or "GRC Third Party"
		try:
			hits = r["fn"]()
		except frappe.PermissionError:
			continue
		except Exception:
			frappe.log_error(title=f"Quality rule failed: {r['code']}")
			failed.append(r["code"])
			continue
		for name, title in hits:
			issues.append({"rule": r["code"], "severity": r["severity"], "area": r["area"], "doctype": dt, "name": name,
				"title": title, "message": _(r["message"])})
	issues.sort(key=lambda i: (SEV_ORDER[i["severity"]], i["area"], i["title"] or ""))
	return issues, failed


@frappe.whitelist()
def scan(area=None, severity=None):
	if not has_app_permission():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	issues, failed = run_scan(area, severity)
	by_sev = {s: 0 for s in SEV_ORDER}
	by_area, by_rule = {}, {}
	for i in issues:
		by_sev[i["severity"]] += 1
		a = by_area.setdefault(i["area"], {"Error": 0, "Warning": 0, "Info": 0})
		a[i["severity"]] += 1
		by_rule[i["rule"]] = by_rule.get(i["rule"], 0) + 1
	rules = [{"code": r["code"], "area": r["area"], "severity": r["severity"], "message": _(r["message"]), "count": by_rule.get(r["code"], 0)}
		for r in RULES]
	return {"issues": issues[:2000], "total": len(issues), "by_severity": by_sev, "by_area": by_area, "rules": rules, "failed_rules": failed,
		"areas": sorted({r["area"] for r in RULES})}


def weekly_digest():
	"""Monday digest of the scan to GRC Managers (runs as Administrator, so it sees every record)."""
	from alphax_grc_suite.tasks import _notify, _role_users

	issues, _f = run_scan()
	if not issues:
		return
	errors = sum(1 for i in issues if i["severity"] == "Error")
	warnings = sum(1 for i in issues if i["severity"] == "Warning")
	top = {}
	for i in issues:
		if i["severity"] != "Info":
			top[i["message"]] = top.get(i["message"], 0) + 1
	lines = "".join(f"<li>{m}: {c}</li>" for m, c in sorted(top.items(), key=lambda x: -x[1])[:10])
	_notify(_role_users("GRC Manager"), _("GRC quality scan: {0} errors, {1} warnings").format(errors, warnings),
		_("The weekly quality scan found these issues:") + f"<ul>{lines}</ul>" +
		_("Open the <a href='{0}'>Quality Scan</a> to fix them.").format(frappe.utils.get_url("/app/grc-quality-scan")))
