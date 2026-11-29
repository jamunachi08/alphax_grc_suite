"""Executes GRC Checks, records runs, files evidence and raises findings."""

import json
import re
import time

import frappe
from frappe import _
from frappe.utils import add_days, add_months, cint, now_datetime, nowdate

from alphax_grc_suite.monitoring.checks import REGISTRY, SkipCheck
from alphax_grc_suite.utils.scoring import SEVERITY_ORDER, sla_due

_REL = re.compile(r"^-(\d+)([dm])$")


def _resolve(value):
	"""'-30d' -> date 30 days ago, '-2m' -> 2 months ago. Other values unchanged."""
	if isinstance(value, str):
		m = _REL.match(value.strip())
		if m:
			n = int(m.group(1))
			return add_days(nowdate(), -n) if m.group(2) == "d" else add_months(nowdate(), -n)
	if isinstance(value, list):
		return [_resolve(v) for v in value]
	return value


def _record_count(doc):
	if not doc.target_doctype:
		raise SkipCheck("Target DocType not set")
	filters = json.loads(doc.filters_json or "[]")
	if isinstance(filters, dict):
		filters = [[k, "=", v] if not isinstance(v, list) else [k, *v] for k, v in filters.items()]
	filters = [[f[0], f[1], _resolve(f[2])] if len(f) == 3 else [f[0], f[1], f[2], _resolve(f[3])] for f in filters]
	title = frappe.get_meta(doc.target_doctype).title_field or "name"
	fields = ["name"] + ([title] if title != "name" else [])
	return frappe.get_all(doc.target_doctype, filters=filters, fields=fields, limit=500, ignore_permissions=True)


def _recent_record(doc):
	"""Pass when at least `min_count` matching records have `date_field` within the last `tolerance_days`."""
	if not doc.target_doctype or not doc.date_field:
		raise SkipCheck("Target DocType and Date Field are required")
	if doc.date_field not in ("creation", "modified") and not frappe.get_meta(doc.target_doctype).has_field(doc.date_field):
		raise SkipCheck(f"{doc.target_doctype}.{doc.date_field} does not exist")
	filters = json.loads(doc.filters_json or "[]")
	if isinstance(filters, dict):
		filters = [[k, "=", v] for k, v in filters.items()]
	filters = [[f[0], f[1], _resolve(f[2])] for f in filters]
	since = add_days(nowdate(), -max(0, cint(doc.tolerance_days)))
	filters.append([doc.date_field, ">=", since])
	found = frappe.db.count(doc.target_doctype, filters)
	need = max(1, cint(doc.min_count))
	return [] if found >= need else [{"found": found, "required": need, "since": str(since), "doctype": doc.target_doctype}]


def execute(check_name, triggered_by="Scheduler"):
	doc = frappe.get_doc("GRC Check", check_name)
	started = time.time()
	status, violations, message = "Pass", [], ""
	try:
		if doc.check_type == "Record Count":
			violations = _record_count(doc)
		elif doc.check_type == "Recent Record":
			violations = _recent_record(doc)
		elif doc.check_type == "External":
			raise SkipCheck("Results for this check arrive through the ingest API")
		else:
			entry = REGISTRY.get(doc.method or doc.name)
			if not entry:
				raise SkipCheck(f"Unknown built-in method {doc.method}")
			violations = entry["fn"]() or []
		violations, suppressed = _apply_exceptions(doc.name, violations)
		status = "Fail" if len(violations) > cint(doc.threshold) else "Pass"
		message = _("{0} violation(s); threshold {1}").format(len(violations), cint(doc.threshold))
		if suppressed:
			message += _("; {0} suppressed by approved exceptions").format(suppressed)
	except SkipCheck as e:
		status, message = "Skipped", str(e)
	except Exception as e:
		status, message = "Error", f"{type(e).__name__}: {e}"
		frappe.log_error(title=f"GRC check {check_name} failed")

	return finalize(doc, status, violations, message, started, triggered_by)


def finalize(doc, status, violations, message, started, triggered_by):
	"""Record a run and apply its consequences (ledger, finding, evidence, KRIs). Shared with the ingest API."""
	run = frappe.get_doc({
		"doctype": "GRC Check Run",
		"check": doc.name,
		"run_on": now_datetime(),
		"status": status,
		"violations": len(violations),
		"duration_ms": int((time.time() - started) * 1000),
		"triggered_by": triggered_by,
		"message": message[:500],
		"details": json.dumps(violations[:200], default=str, indent=1),
	}).insert(ignore_permissions=True)

	previous_status = doc.last_status
	doc.db_set({"last_run_on": run.run_on, "last_status": status, "last_violations": len(violations)},
		update_modified=False)
	if status in ("Pass", "Fail") and previous_status != status and previous_status in ("Pass", "Fail", "Not Run", None):
		from alphax_grc_suite.utils.ledger import record

		record("Check Failed" if status == "Fail" else "Check Passed", "GRC Check", doc.name, previous_status, status,
			message, {"run": run.name, "violations": len(violations)})
	if doc.control:
		frappe.db.set_value("GRC Control", doc.control, "last_check_status",
			f"{status} · {doc.check_code} · {run.run_on:%Y-%m-%d %H:%M}", update_modified=False)

	if status == "Fail" and cint(doc.auto_finding):
		_raise_finding(doc, run, violations)
	if status == "Pass" and cint(doc.auto_evidence) and doc.control:
		_file_evidence(doc, run)
	_feed_kris(doc, len(violations))
	return run


def _raise_finding(doc, run, violations):
	open_existing = frappe.db.exists("GRC Finding", {
		"source_type": "Automated Check", "source_doctype": "GRC Check", "source_name": doc.name,
		"status": ("in", ("Open", "Action Planned", "In Remediation", "Pending Validation")),
	})
	if open_existing:
		frappe.get_doc("GRC Finding", open_existing).add_comment(
			"Comment", _("Check failed again on {0}: {1} violation(s). Run {2}.").format(run.run_on, len(violations), run.name))
		from alphax_grc_suite.utils.ledger import record

		record("Finding Recurred", "GRC Finding", open_existing, None, len(violations), doc.title, {"run": run.name})
		return
	owner = frappe.db.get_value("GRC Control", doc.control, "control_owner") if doc.control else None
	frappe.get_doc({
		"doctype": "GRC Finding",
		"title": _("Automated check failed: {0}").format(doc.title)[:140],
		"severity": doc.severity or "Medium",
		"source_type": "Automated Check",
		"source_doctype": "GRC Check",
		"source_name": doc.name,
		"control": doc.control,
		"condition": _("{0} violation(s) detected by {1}. See run {2}.").format(len(violations), doc.check_code, run.name),
		"criteria": doc.description,
		"finding_owner": owner,
		"due_date": sla_due(doc.severity),
	}).insert(ignore_permissions=True)


def _apply_exceptions(check, violations):
	from alphax_grc_suite.grc_monitoring.doctype.grc_exception.grc_exception import active_suppressions

	rules = active_suppressions(check)
	if not rules:
		return violations, 0
	keep, hits = [], {}
	for v in violations:
		blob = json.dumps(v, default=str).lower()
		matched = next((name for name, values in rules if any(val.lower() in blob for val in values)), None)
		if matched:
			hits[matched] = hits.get(matched, 0) + 1
		else:
			keep.append(v)
	for name, _vals in rules:
		frappe.db.set_value("GRC Exception", name, "suppressed_count", hits.get(name, 0), update_modified=False)
	return keep, len(violations) - len(keep)


def _file_evidence(doc, run):
	# one automated evidence record per control per day is enough
	if frappe.db.exists("GRC Evidence", {"control": doc.control, "evidence_type": "Automated Check Result",
			"collected_on": nowdate(), "title": ("like", f"%{doc.check_code}%")}):
		return
	frappe.get_doc({
		"doctype": "GRC Evidence",
		"title": f"{doc.check_code}: {doc.title} — Pass",
		"evidence_type": "Automated Check Result",
		"control": doc.control,
		"collected_on": nowdate(),
		"collected_by": "Administrator",
		"valid_until": add_days(nowdate(), {"Hourly": 2, "Daily": 7, "Weekly": 14, "Monthly": 45}.get(doc.frequency, 30)),
		"review_status": "Accepted",
		"check_run": run.name,
		"notes": run.message,
	}).insert(ignore_permissions=True)


def _feed_kris(doc, value):
	for name in frappe.get_all("GRC KRI", filters={"source": "Automated Check", "check": doc.name}, pluck="name"):
		frappe.get_doc("GRC KRI", name).record(value, note=f"auto: {doc.check_code}")


def _run_frequency(freq):
	for name in frappe.get_all("GRC Check", filters={"enabled": 1, "frequency": freq, "check_type": ("!=", "External")}, pluck="name"):
		try:
			execute(name)
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"GRC check runner: {name}")


def run_hourly():
	_run_frequency("Hourly")


def run_daily():
	_run_frequency("Daily")
	_purge_old_runs()


def run_weekly():
	_run_frequency("Weekly")


def run_monthly():
	_run_frequency("Monthly")


def _purge_old_runs(days=180):
	frappe.db.delete("GRC Check Run", {"creation": ("<", add_days(nowdate(), -days)), "status": ("in", ("Pass", "Skipped"))})


@frappe.whitelist()
def run_now(check):
	frappe.has_permission("GRC Check", "write", throw=True)
	run = execute(check, triggered_by=frappe.session.user)
	return {"name": run.name, "status": run.status, "violations": run.violations, "message": run.message}


@frappe.whitelist()
def builtin_catalog():
	return [{"method": k, "title": v["title"], "description": v["description"]} for k, v in sorted(REGISTRY.items())]


def severity_rank(sev):
	return SEVERITY_ORDER.get(sev, 0)
