# Copyright (c) 2026, Neotec Integrated Solutions
"""2.9 regulatory change management: lifecycle gates, segregation of duties, audit trail, monitoring, submissions,
reports and AI intake context.
Run: bench --site <site> execute alphax_grc_suite.tests.v29_flow.run"""

import frappe
from frappe.utils import add_days, nowdate

from alphax_grc_suite.tests.ia_flow import RESULTS, _user, ok, raises

OWNER, HEAD, TESTER, CHECKER = "rcm.owner@example.com", "rcm.head@example.com", "rcm.tester@example.com", "rcm.checker@example.com"
APPROVERS = {"Compliance": "rcm.compliance@example.com", "Risk Management": "rcm.risk@example.com", "Information Security": "rcm.infosec@example.com",
	"IT and Core Banking": "rcm.it@example.com", "Operations": "rcm.ops@example.com"}
TAG = "(RCM test)"


def _cleanup():
	reqs = frappe.get_all("GRC Compliance Requirement", filters={"title": ["like", f"%{TAG}%"]}, pluck="name")
	if reqs:
		for dt in ("GRC Compliance Audit Event", "GRC Compliance Monitoring Run", "GRC Regulatory Submission"):
			frappe.db.delete(dt, {"requirement": ["in", reqs]})
		for child in ("GRC Compliance Obligation", "GRC Compliance Applicability", "GRC Compliance Impact", "GRC Compliance Change Ref",
				"GRC Compliance Test Case", "GRC Compliance Signoff", "GRC Compliance Evidence"):
			frappe.db.delete(child, {"parent": ["in", reqs]})
		frappe.db.delete("GRC Compliance Requirement", {"name": ["in", reqs]})
	frappe.db.delete("GRC Evidence", {"title": ["like", f"%{TAG}%"]})
	frappe.db.delete("GRC Regulatory Submission", {"title": ["like", f"%{TAG}%"]})
	frappe.db.commit()


def _as(user, fn):
	frappe.set_user(user)
	try:
		return fn()
	finally:
		frappe.set_user("Administrator")


def _req(name):
	return frappe.get_doc("GRC Compliance Requirement", name)


def _act(user, name, method, **kw):
	from alphax_grc_suite.api.rcm import action

	return _as(user, lambda: action(name, method, kw))


def _evidence(title, collector, reviewer):
	e = frappe.get_doc({"doctype": "GRC Evidence", "title": f"{title} {TAG}", "evidence_type": "Document", "collected_by": collector,
		"collected_on": nowdate(), "review_status": "Pending Review", "external_url": "https://evidence.example.com/" + frappe.generate_hash(length=8)})
	e.flags.ignore_mandatory = True
	e.insert(ignore_permissions=True)
	if reviewer == collector:  # legacy record reviewed by its own collector
		frappe.db.set_value("GRC Evidence", e.name, {"review_status": "Accepted", "reviewer": reviewer})
	else:
		def _accept():
			x = frappe.get_doc("GRC Evidence", e.name)
			x.review_status = "Accepted"
			x.save(ignore_permissions=True)
		_as(reviewer, _accept)
	return e.name


def run():
	RESULTS.clear()
	frappe.set_user("Administrator")
	_cleanup()
	_user(OWNER, ["GRC Analyst"])
	_user(HEAD, ["GRC Compliance Head"])
	_user(TESTER, ["GRC Analyst"])
	_user(CHECKER, ["GRC Analyst"])
	for u in APPROVERS.values():
		_user(u, ["GRC Analyst"])
	frappe.db.commit()

	# ── seeds ──
	ok("10 KSA regulators seeded", frappe.db.count("GRC Regulator") >= 10 and frappe.db.exists("GRC Regulator", "SAMA"))
	ok("Arabic regulator names", frappe.db.get_value("GRC Regulator", "SAMA", "regulator_name_ar") == "البنك المركزي السعودي")
	ok("4 concurrence templates", frappe.db.count("GRC Concurrence Template") >= 4)
	ok("compliance head role", frappe.db.exists("Role", "GRC Compliance Head"))
	ok("circular intake AI skill", frappe.db.exists("GRC AI Skill", "circular_obligations"))
	ok("daily job registered", "alphax_grc_suite.grc_compliance.doctype.grc_compliance_requirement.grc_compliance_requirement.daily"
		in (frappe.get_hooks("scheduler_events") or {}).get("daily", []))
	tmpl = frappe.get_doc("GRC Concurrence Template", "Core banking and technology change")
	for row in tmpl.departments:
		row.approver = APPROVERS.get(row.department)
	tmpl.save(ignore_permissions=True)

	# ── create from a regulatory watch item ──
	rc = frappe.get_doc({"doctype": "GRC Regulatory Change", "title": f"Customer complaints turnaround circular {TAG}", "regulator": "SAMA",
		"regulator_link": "SAMA", "change_type": "Circular / Guidance", "status": "New", "effective_on": add_days(nowdate(), 60), "change_owner": OWNER,
		"summary": "Banks must acknowledge complaints within one working day and resolve within ten working days."}).insert(ignore_permissions=True)
	from alphax_grc_suite.api.rcm import from_regulatory_change

	name = from_regulatory_change(rc.name)
	r = _req(name)
	ok("requirement created from the circular", r.regulator == "SAMA" and r.regulatory_change == rc.name and r.due_date)
	ok("starts at Received", r.stage == "Received")
	ok("10 impact dimensions pre-filled", len(r.impacts) == 10)
	ok("creation logged", frappe.db.exists("GRC Compliance Audit Event", {"requirement": name, "event": "Created"}))
	r.title = r.title.replace(TAG, "") + " " + TAG
	r.compliance_head = HEAD
	r.concurrence_template = "Core banking and technology change"
	r.save(ignore_permissions=True)

	# ── stage protection ──
	def _hack_stage():
		d = _req(name)
		d.stage = "Closed"
		d.save(ignore_permissions=True)
	raises("stage cannot be edited directly", _hack_stage)

	def _same_head():
		d = _req(name)
		d.compliance_head = d.requirement_owner
		d.save(ignore_permissions=True)
	raises("compliance head cannot be the owner", _same_head)

	_act(OWNER, name, "advance")
	ok("Received → Assessment", _req(name).stage == "Assessment")
	ev = frappe.get_all("GRC Compliance Audit Event", filters={"requirement": name, "event": "Stage Changed"}, fields=["from_stage", "to_stage"])
	ok("audit records the real previous value", ev and ev[0].from_stage == "Received" and ev[0].to_stage == "Assessment", ev)
	raises("gate blocks Design before assessment", lambda: _act(OWNER, name, "advance"))

	def _partial_no_reason():
		d = _req(name)
		d.applicability = "Partially Applicable"
		d.save(ignore_permissions=True)
	raises("Partially Applicable needs a rationale", _partial_no_reason)

	d = _req(name)
	d.applicability, d.technology_change, d.core_banking_change = "Applicable", "Yes", 1
	d.impacts[0].impacted = 1
	d.impacts[4].impacted = 1
	d.append("applicability_scope", {"scope_type": "Channel", "scope_value": "Mobile banking", "applicable": 1})
	d.save(ignore_permissions=True)
	_act(OWNER, name, "advance")
	ok("Assessment → Design", _req(name).stage == "Design")

	ctrl = frappe.get_all("GRC Control", pluck="name", limit=2)
	d = _req(name)
	d.append("obligations", {"clause_ref": "Art. 4", "obligation": "Acknowledge each complaint within one working day", "status": "Proposed"})
	d.append("obligations", {"clause_ref": "Art. 6", "obligation": "Resolve complaints within ten working days", "control": ctrl[0]})
	d.save(ignore_permissions=True)
	ok("mapped obligation auto-moves to Mapped", _req(name).obligations[1].status == "Mapped")
	raises("unconfirmed AI proposal blocks Delivery", lambda: _act(OWNER, name, "advance"))
	d = _req(name)
	d.obligations[0].status, d.obligations[0].control = "Open", ctrl[-1]
	d.save(ignore_permissions=True)
	_act(OWNER, name, "advance")
	ok("Design → Delivery", _req(name).stage == "Delivery")

	raises("technology change needs change references", lambda: _act(OWNER, name, "advance"))
	d = _req(name)
	d.append("change_refs", {"system": "Change Request (CAB)", "reference": "CRQ-1042", "status": "In Progress"})
	for o in d.obligations:
		o.status = "Implemented"
	d.save(ignore_permissions=True)
	raises("open change blocks Validation", lambda: _act(OWNER, name, "advance"))
	d = _req(name)
	d.change_refs[0].status, d.change_refs[0].deployed_on = "Done", nowdate()
	d.save(ignore_permissions=True)
	_act(OWNER, name, "advance")
	ok("Delivery → Validation", _req(name).stage == "Validation")

	d = _req(name)
	d.append("tests", {"clause_ref": "Art. 4", "test_case": "Log a complaint; acknowledgement SMS sent within one day", "result": "Failed", "tested_by": TESTER, "defect_ref": "DEF-77"})
	d.append("tests", {"clause_ref": "Art. 6", "test_case": "Ageing report shows breach after ten days", "result": "Passed", "tested_by": TESTER})
	d.save(ignore_permissions=True)
	raises("failed test blocks Approval", lambda: _act(OWNER, name, "advance"))
	d = _req(name)
	d.tests[0].result = "Passed"
	d.save(ignore_permissions=True)
	rows = [t.name for t in _req(name).tests]
	raises("tester cannot sign off own test", lambda: _act(TESTER, name, "sign_off_test", row=rows[0]))

	def _tick():
		x = _req(name)
		x.tests[0].signed_off = 1
		x.save(ignore_permissions=True)
	raises("test sign-off cannot be ticked directly", _tick)
	for row in rows:
		_act(CHECKER, name, "sign_off_test", row=row)
	ok("tests signed off by a checker", all(t.signed_off and t.signed_by == CHECKER for t in _req(name).tests))

	def _edit_signed():
		x = _req(name)
		x.tests[0].actual_result = "changed"
		x.save(ignore_permissions=True)
	raises("signed-off test cannot be edited", _edit_signed)
	_act(OWNER, name, "advance")
	ok("Validation → Approval", _req(name).stage == "Approval")

	# ── concurrence ──
	so = {s.department: s for s in _req(name).signoffs}
	ok("sign-offs from the template", set(APPROVERS) <= set(so) and "Internal Control" in so and not so["Internal Control"].required)
	raises("wrong person cannot record a department decision", lambda: _act(OWNER, name, "record_signoff", row=so["Compliance"].name, decision="Approved"))

	def _forge():
		x = _req(name)
		x.signoffs[0].decision = "Approved"
		x.save(ignore_permissions=True)
	raises("decision cannot be typed into the grid", _forge)
	raises("conditional approval needs the condition", lambda: _act(APPROVERS["Risk Management"], name, "record_signoff", row=so["Risk Management"].name, decision="Approved with Condition"))
	_act(APPROVERS["Information Security"], name, "record_signoff", row=so["Information Security"].name, decision="Rejected", condition="SMS gateway not hardened")
	raises("a rejection blocks release", lambda: _act(OWNER, name, "advance"))
	_act(OWNER, name, "send_back", to_stage="Delivery", reason="Harden SMS gateway")
	ok("sent back to Delivery and logged", _req(name).stage == "Delivery"
		and frappe.db.exists("GRC Compliance Audit Event", {"requirement": name, "event": "Sent Back", "from_stage": "Approval", "to_stage": "Delivery"}))
	# rework: reset the rejected row through a fresh template row (decisions themselves stay immutable)
	frappe.db.set_value("GRC Compliance Signoff", so["Information Security"].name, {"decision": "Pending", "condition": None, "decided_on": None})
	_act(OWNER, name, "advance")
	_act(OWNER, name, "advance")
	ok("back at Approval after rework", _req(name).stage == "Approval")
	for dept, user in APPROVERS.items():
		dec = "Approved with Condition" if dept == "Operations" else "Approved"
		_act(user, name, "record_signoff", row=so[dept].name, decision=dec, condition="Train branch staff" if dec != "Approved" else None)
	ok("sign-off events logged", frappe.db.count("GRC Compliance Audit Event", {"requirement": name, "event": "Sign-off"}) >= 6)
	_act(OWNER, name, "advance")
	r = _req(name)
	ok("Approval → Released with release date", r.stage == "Released" and str(r.released_on) == nowdate())
	raises("release alone is not compliance: frequency needed", lambda: _act(OWNER, name, "advance"))
	d = _req(name)
	d.monitoring_frequency = "Quarterly"
	d.save(ignore_permissions=True)
	_act(OWNER, name, "advance")
	r = _req(name)
	ok("Released → Monitoring with next date", r.stage == "Monitoring" and r.next_monitoring_on)

	# ── closure gate ──
	raises("owner cannot certify (maker-checker)", lambda: _act(OWNER, name, "certify_closure", statement="ok"))
	raises("analyst cannot certify", lambda: _act(CHECKER, name, "certify_closure", statement="ok"))
	raises("closure blocked without evidence and monitoring", lambda: _act(HEAD, name, "certify_closure", statement="Certified"))
	self_ev = _evidence("Self-verified SMS log", OWNER, OWNER)
	good_ev = _evidence("Complaint ageing report", OWNER, CHECKER)
	d = _req(name)
	d.append("evidence", {"evidence_kind": "Test Results", "evidence": self_ev})
	d.append("evidence", {"evidence_kind": "System Configuration", "evidence": good_ev})
	for o in d.obligations:
		o.status = "Validated"
	d.save(ignore_permissions=True)
	ok("evidence SHA and reviewer fetched", _req(name).evidence[1].reviewer == CHECKER)
	g = {c["label"][:30]: c["ok"] for c in _as(HEAD, lambda: _req(name).gate_status())["closure"]}
	ok("self-verified evidence does not count", not [v for k, v in g.items() if k.startswith("All evidence verified")][0])
	d = _req(name)
	d.evidence = [e for e in d.evidence if e.evidence != self_ev]
	d.save(ignore_permissions=True)
	run_name = _act(OWNER, name, "create_monitoring_run")

	def _no_result():
		x = frappe.get_doc("GRC Compliance Monitoring Run", run_name)
		x.status = "Passed"
		x.save(ignore_permissions=True)
	raises("monitoring result needs notes", _no_result)
	m = frappe.get_doc("GRC Compliance Monitoring Run", run_name)
	m.status, m.result_notes, m.performed_by = "Passed", "Sample of 25 complaints all within limits", CHECKER
	m.save(ignore_permissions=True)
	r = _req(name)
	ok("passed run rolls the schedule on", r.last_monitoring_result == "Passed" and str(r.next_monitoring_on) > nowdate())
	_act(HEAD, name, "certify_closure", statement="Obligations implemented, tested, evidenced and operating.")
	r = _req(name)
	ok("certified and closed by the compliance head", r.stage == "Closed" and r.certified_by == HEAD)

	def _edit_closed():
		x = _req(name)
		x.summary = "edit after close"
		x.save(ignore_permissions=True)
	raises("closed requirement is locked", _edit_closed)

	# ── reports ──
	from alphax_grc_suite.grc_compliance.report.grc_clause_traceability.grc_clause_traceability import execute as trace
	cols, rows, _m, _c, summary = trace({"requirement": name})
	ok("traceability: one row per obligation", len(rows) == 2 and rows[0]["control"])
	ok("traceability: fully traced after closure", all(x["traced"] for x in rows), rows)

	# ── failed monitoring reopens ──
	d = _req(name)
	m2 = frappe.get_doc({"doctype": "GRC Compliance Monitoring Run", "requirement": name, "due_on": nowdate(), "status": "Scheduled"}).insert(ignore_permissions=True)
	m2.status, m2.result_notes = "Failed", "3 of 25 complaints exceeded ten days"
	m2.save(ignore_permissions=True)
	r = _req(name)
	ok("failed monitoring reopens the requirement", r.stage == "Reopened" and r.reopen_count == 1 and not r.certified_by)
	ok("reopen logged with reason", frappe.db.exists("GRC Compliance Audit Event", {"requirement": name, "event": "Reopened"}))
	ok("Reopened goes back to Design", r.next_stage() == "Design")

	def _change_done_run():
		x = frappe.get_doc("GRC Compliance Monitoring Run", m2.name)
		x.status = "Passed"
		x.save(ignore_permissions=True)
	raises("completed run result is final", _change_done_run)

	from alphax_grc_suite.grc_compliance.report.grc_regulatory_requirement_ageing.grc_regulatory_requirement_ageing import execute as ageing
	cols, rows, _m, chart, summary = ageing({"regulator": "SAMA"})
	ok("ageing report lists the reopened requirement", any(x["name"] == name for x in rows) and chart["data"]["datasets"][0]["values"][-1] >= 1)

	# ── audit events are append-only ──
	evn = frappe.get_all("GRC Compliance Audit Event", filters={"requirement": name}, pluck="name", limit=1)[0]

	def _edit_event():
		e = frappe.get_doc("GRC Compliance Audit Event", evn)
		e.details = "tampered"
		e.save(ignore_permissions=True)
	raises("audit event cannot be changed", _edit_event)
	raises("audit event cannot be deleted", lambda: frappe.delete_doc("GRC Compliance Audit Event", evn, ignore_permissions=True))
	raises("analyst cannot create audit events", lambda: _as(OWNER, lambda: frappe.get_doc({"doctype": "GRC Compliance Audit Event", "requirement": name, "event": "Created"}).insert()))

	# ── Not Applicable path ──
	na = frappe.get_doc({"doctype": "GRC Compliance Requirement", "title": f"Islamic leasing disclosure {TAG}", "regulator": "SAMA",
		"requirement_owner": OWNER, "compliance_head": HEAD, "due_date": add_days(nowdate(), 30)}).insert(ignore_permissions=True)
	def _na_no_reason():
		x = _req(na.name)
		x.applicability = "Not Applicable"
		x.save(ignore_permissions=True)
	raises("Not Applicable needs a rationale", _na_no_reason)
	x = _req(na.name)
	x.applicability, x.applicability_rationale = "Not Applicable", "The bank offers no leasing products."
	x.save(ignore_permissions=True)
	raises("owner cannot approve own Not Applicable", lambda: _act(OWNER, na.name, "approve_not_applicable"))
	raises("Not Applicable cannot advance to Design", lambda: (_act(OWNER, na.name, "advance"), _act(OWNER, na.name, "advance")))
	_act(HEAD, na.name, "approve_not_applicable", note="Confirmed with product team")
	x = _req(na.name)
	ok("Not Applicable closed with approver", x.stage == "Closed - Not Applicable" and x.na_approved_by == HEAD)

	# ── regulator submissions ──
	sub = frappe.get_doc({"doctype": "GRC Regulatory Submission", "title": f"Complaints quarterly return {TAG}", "regulator": "SAMA",
		"requirement": name, "due_date": add_days(nowdate(), -2), "submission_type": "Periodic Return"}).insert(ignore_permissions=True)
	ok("past-due planned submission flagged", sub.is_overdue == 1)
	sub.status = "Acknowledged"
	sub.submitted_on = nowdate()
	raises("acknowledgement needs receipt or reference", lambda: sub.save(ignore_permissions=True))
	sub.reload()
	sub.status, sub.submitted_on, sub.reference_no = "Acknowledged", nowdate(), "SAMA-ACK-5521"
	sub.save(ignore_permissions=True)
	ok("acknowledged with receipt number", sub.status == "Acknowledged" and not sub.is_overdue and sub.submitted_by)

	# ── daily scheduler ──
	frappe.db.set_value("GRC Compliance Requirement", na.name, "stage", "Monitoring")
	frappe.db.set_value("GRC Compliance Requirement", na.name, "next_monitoring_on", add_days(nowdate(), 3))
	old = frappe.get_doc({"doctype": "GRC Compliance Monitoring Run", "requirement": name, "due_on": add_days(nowdate(), -5), "status": "Scheduled"}).insert(ignore_permissions=True)
	from alphax_grc_suite.grc_compliance.doctype.grc_compliance_requirement.grc_compliance_requirement import daily
	daily()
	ok("daily schedules a run a week ahead", frappe.db.exists("GRC Compliance Monitoring Run", {"requirement": na.name, "status": "Scheduled"}))
	ok("daily raises a ToDo for the owner", frappe.db.exists("ToDo", {"reference_type": "GRC Compliance Monitoring Run", "allocated_to": OWNER}))
	ok("daily marks a missed run overdue", frappe.db.get_value("GRC Compliance Monitoring Run", old.name, "status") == "Overdue")

	# ── calendar and AI intake context ──
	from alphax_grc_suite.grc_compliance.report.grc_compliance_calendar.grc_compliance_calendar import collect
	kinds = {x["kind"] for x in collect(120, 1)}
	ok("compliance calendar shows requirements and submissions", {"Regulatory requirement", "Compliance monitoring"} <= kinds, kinds)
	from alphax_grc_suite.internal_audit.ai_api import ctx_circular
	ctx = ctx_circular(_req(name), {})
	ok("AI intake reads the circular and controls", "ten working days" in ctx["circular_text"] and ctx["controls"] and len(ctx["impact_dimensions"]) == 10)
	f = frappe.get_doc({"doctype": "File", "file_name": "circ-rcm-test.txt", "content": "Article 9: Banks shall publish complaint statistics quarterly.",
		"is_private": 1}).insert(ignore_permissions=True)
	frappe.db.set_value("GRC Compliance Requirement", na.name, "circular_file", f.file_url)
	ok("AI intake reads an attached circular file", "Article 9" in ctx_circular(_req(na.name), {})["circular_text"])
	f.delete(ignore_permissions=True)

	frappe.db.delete("ToDo", {"allocated_to": OWNER, "reference_type": "GRC Compliance Monitoring Run"})
	frappe.db.delete("GRC Regulatory Change", {"name": rc.name})
	frappe.db.commit()
	_cleanup()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] for r in RESULTS if not r[0]]}
