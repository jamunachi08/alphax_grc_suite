"""End-to-end smoke test. Run on a scratch site (it creates demo records):

	bench --site <site> execute alphax_grc_suite.tests.smoke.run

Rolls back at the end unless keep=1 is passed:
	bench --site <site> execute alphax_grc_suite.tests.smoke.run --kwargs "{'keep': 1}"
"""

import json

import frappe
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

RESULTS = []


def ok(label, cond, detail=""):
	RESULTS.append((label, bool(cond), detail))
	print(("PASS " if cond else "FAIL ") + label + (f"  [{detail}]" if detail else ""))


def _no_commit():
	"""Scheduled jobs commit; suppress that so the whole run can be rolled back."""
	real = frappe.db.commit
	frappe.db.commit = lambda *a, **k: None
	return real


def run(keep=0):
	frappe.set_user("Administrator")
	frappe.flags.mute_emails = True
	real_commit = _no_commit() if not int(keep) else None
	try:
		_run()
	except Exception as e:
		import traceback

		ok(f"suite aborted by unexpected {type(e).__name__}: {e}", False, traceback.format_exc(limit=3))
	finally:
		if real_commit:
			frappe.db.commit = real_commit
		passed = sum(1 for r in RESULTS if r[1])
		print(f"\n{passed}/{len(RESULTS)} checks passed")
		if not int(keep):
			frappe.db.rollback()
			print("rolled back")
		else:
			frappe.db.commit()
	if passed != len(RESULTS):
		raise SystemExit(1)


def _user(email, roles):
	if not frappe.db.exists("User", email):
		u = frappe.get_doc({"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0,
			"roles": [{"role": r} for r in roles]})
		u.flags.ignore_password_policy = True
		u.insert(ignore_permissions=True)
	return email


def _run():
	from alphax_grc_suite.setup.demo import create_demo

	analyst = _user("analyst@grc.test", ["GRC Analyst", "Risk Owner", "Control Owner"])
	manager = _user("manager@grc.test", ["GRC Manager"])

	res = create_demo()
	ok("demo dataset created", res.get("status") in ("created", "exists"), res)

	# ── Risk scoring
	r = frappe.get_doc("GRC Risk", {"title": "Ransomware encrypts ERP and backups"})
	ok("inherent score 5x5=25", r.inherent_score == 25, r.inherent_score)
	ok("inherent rating Critical", r.inherent_rating == "Critical")
	ok("residual reduced by controls", 0 < r.residual_score < r.inherent_score, f"{r.residual_score} prev={r.preventive_effectiveness} resp={r.responsive_effectiveness}")
	before = r.residual_score
	c = frappe.get_doc("GRC Control", "AXC-OPS-03")
	c.operating_effectiveness = "Effective"
	c.design_effectiveness = "Effective"
	c.save()
	r.reload()
	ok("control improvement propagates to risk", r.residual_score <= before, f"{before}->{r.residual_score}")
	r.override_residual = 1
	r.residual_likelihood = "Rare"
	r.residual_impact = "Insignificant"
	r.override_reason = "test"
	r.save()
	ok("residual override honoured", r.residual_score == 1 and r.within_appetite == 1)

	# ── Risk acceptance (manager approves analyst request)
	r2 = frappe.get_doc("GRC Risk", {"title": "Prolonged WMS outage stops dispatch"})
	acc = frappe.get_doc({"doctype": "GRC Risk Acceptance", "risk": r2.name, "requested_by": analyst,
		"valid_until": add_days(nowdate(), 90), "justification": "Replacement funded next FY"}).insert()
	frappe.set_user(manager)
	acc.reload()
	acc.submit()
	frappe.set_user("Administrator")
	ok("risk acceptance approved and linked", frappe.db.get_value("GRC Risk", r2.name, "acceptance") == acc.name)

	# ── Assessment
	asm = frappe.get_doc({"doctype": "GRC Assessment", "title": "Smoke ECC", "framework": "NCA-ECC-2",
		"status": "In Progress", "lead_assessor": analyst}).insert()
	asm.load_requirements(prefill=1)
	ok("assessment loaded 28 ECC subdomains", len(asm.items) == 28, len(asm.items))
	ok("assessment prefilled from controls", any(i.status != "Not Assessed" for i in asm.items))
	for i in asm.items[:5]:
		i.status = "Not Implemented"
	asm.items[5].status = "Not Applicable"
	asm.items[5].justification = "No email service in scope"
	asm.save()
	n = asm.generate_findings()
	ok("gap findings generated", n >= 5, n)
	ok("compliance % computed", asm.compliance_pct >= 0, asm.compliance_pct)
	try:
		asm.items[6].status = "Not Applicable"
		asm.items[6].justification = ""
		asm.save()
		ok("N/A without justification rejected", False)
	except frappe.ValidationError:
		ok("N/A without justification rejected", True)
	asm.reload()

	# ── Finding & action lifecycle
	f = frappe.get_doc("GRC Finding", {"source_name": asm.name})
	act = f.create_action("Fix gap", analyst)
	f.reload()
	ok("finding moves to Action Planned", f.status == "Action Planned")
	try:
		f.status = "Closed"
		f.save()
		ok("finding cannot close with open actions", False)
	except frappe.ValidationError:
		ok("finding cannot close with open actions", True)
	a = frappe.get_doc("GRC Action", act)
	a.status = "Closed"
	a.completion_notes = "Done"
	a.save()
	ok("action closed and verified", a.verified_by == "Administrator" and a.closed_on)
	f.reload()
	ok("finding auto-moves to Pending Validation", f.status == "Pending Validation", f.status)

	# ── Control test submit updates control + raises finding on failure
	t = frappe.get_doc({"doctype": "GRC Control Test", "control": "AXC-IAM-01", "test_type": "Operating Effectiveness",
		"population": 200, "sample_size": 25, "exceptions": 3, "result": "Pass with Exceptions"}).insert()
	t.submit()
	ok("control test updates operating effectiveness",
		frappe.db.get_value("GRC Control", "AXC-IAM-01", "operating_effectiveness") == "Partially Effective")
	ok("control test raised finding", bool(t.finding))

	# ── Policy lifecycle + acknowledgements
	p = frappe.get_doc("GRC Policy", {"policy_code": "POL-ISP"})
	p.policy_owner = analyst
	p.approver = manager
	p.content = "<p>Test policy</p>"
	p.save()
	p.submit_for_review()
	frappe.set_user(manager)
	p.reload()
	p.approve()
	p.publish()
	frappe.set_user("Administrator")
	p.reload()
	ok("policy published with review date", p.status == "Published" and p.next_review_date)
	ok("acknowledgements issued", p.ack_total >= 2, p.ack_total)
	ack = frappe.get_value("GRC Policy Acknowledgement", {"policy": p.name, "user": analyst})
	frappe.set_user(analyst)
	from alphax_grc_suite.grc_governance.doctype.grc_policy.grc_policy import acknowledge

	acknowledge(ack)
	frappe.set_user("Administrator")
	ok("staff acknowledgement recorded", frappe.db.get_value("GRC Policy Acknowledgement", ack, "status") == "Acknowledged")
	newv = p.new_version("Annual refresh")
	ok("new version created as draft", frappe.db.get_value("GRC Policy", newv, "status") == "Draft", newv)

	# ── Checks (all built-ins)
	from alphax_grc_suite.monitoring.runner import execute

	statuses = {}
	for chk in frappe.get_all("GRC Check", pluck="name"):
		statuses[chk] = execute(chk, triggered_by="smoke").status
	ok("all checks executed without Error", all(s != "Error" for s in statuses.values()), json.dumps(statuses))
	ok("failing check raised a finding", frappe.db.exists("GRC Finding", {"source_type": "Automated Check"}))
	rc = frappe.get_doc({"doctype": "GRC Check", "check_code": "CHK-TEST-" + frappe.generate_hash(length=6), "title": "Draft policies", "check_type": "Record Count",
		"target_doctype": "GRC Policy", "filters_json": '[["status","=","Draft"],["creation",">","-30d"]]', "threshold": 100}).insert()
	ok("record-count check runs with relative dates", execute(rc.name).status == "Pass")

	# ── Privacy
	inc = frappe.get_doc("GRC Incident", {"title": ("like", "Phishing led%")})
	ok("breach notification deadline set (72h)", inc.notify_deadline and inc.regulator_notify_required)
	try:
		inc.status = "Closed"
		inc.root_cause = "Phish"
		inc.save()
		ok("cannot close breach without SDAIA notification", False)
	except frappe.ValidationError:
		ok("cannot close breach without SDAIA notification", True)
	inc.reload()
	inc.sdaia_notified_on = now_datetime()
	inc.status = "Closed"
	inc.root_cause = "Phish"
	inc.save()
	ok("notification inside 72h not flagged as breached", inc.deadline_breached == 0)
	dsr = frappe.get_doc("GRC Data Subject Request", {"requester_name": "Demo requester"})
	ok("DSR due date = received + 30d", str(dsr.due_date) == str(add_days(dsr.received_on, 30)))
	try:
		frappe.get_doc({"doctype": "GRC Processing Activity", "activity_name": "X", "purpose": "x", "legal_basis": "Consent",
			"cross_border": 1}).insert()
		ok("cross-border without mechanism rejected", False)
	except frappe.ValidationError:
		ok("cross-border without mechanism rejected", True)

	# ── Third party & AI
	tp = frappe.get_doc("GRC Third Party", "Gulf Cloud CRM (demo)")
	ok("vendor composite risk computed", tp.risk_score > 0 and tp.risk_tier and tp.assessment_score, f"{tp.risk_score} {tp.risk_tier}")
	ai = frappe.get_doc("GRC AI System", "Customer service chatbot (demo)")
	ok("AI system classified Limited with obligations", ai.risk_class == "Limited" and len(ai.obligations) >= 3, ai.risk_class)
	ok("AI evaluation rolled up (ASR 3.5%)", abs(ai.latest_asr - 3.5) < 0.01 and ai.latest_result, f"{ai.latest_asr} {ai.latest_result}")
	ai.decisions_about_people = 1
	ai.load_obligations()
	ai.save()
	ok("reclassified High on significant decisions", ai.risk_class == "High")

	# ── Asset residency
	crm = frappe.get_doc("GRC Asset", "AST-CRM")
	ok("residency issue detected for Restricted data outside KSA", crm.residency_issue == 1)

	# ── Cockpit, readiness, management review
	from alphax_grc_suite.api.cockpit import cockpit_data, readiness

	cd = cockpit_data()
	ok("cockpit data assembles", cd["kpis"]["open_risks"] >= 5 and cd["heatmap"]["residual"]["cells"])
	rd = readiness("NCA-ECC-2")
	ok("readiness score in range", 0 <= rd["score"] <= 100, rd)
	mr = frappe.get_doc({"doctype": "GRC Management Review", "title": "Q4 review", "meeting_date": nowdate()}).insert()
	mr.pull_inputs()
	ok("management review inputs captured", bool(mr.inputs_snapshot))

	# ── Reports
	from frappe.desk.query_report import run as run_report

	for rep, filters in (("GRC Risk Register", {}), ("GRC Framework Coverage", {"framework": "ISO-27001-2022", "compare_with": "NCA-ECC-2"}),
			("GRC Statement of Applicability", {"assessment": asm.name}), ("GRC Overdue Items", {}), ("GRC Control Effectiveness", {})):
		out = run_report(rep, filters=filters)
		ok(f"report {rep}", out and out.get("result") is not None, len(out.get("result") or []))

	# ── Agent tools with human-in-the-loop
	from alphax_grc_suite.api import agent

	ok("agent manifest lists tools", len(agent.manifest()) >= 10)
	prop = agent.call("propose_risk_update", {"name": r2.name, "changes": {"treatment_notes": "via agent"}})
	ok("write tool returns preview, not a save", prop["requires_confirmation"] and
		frappe.db.get_value("GRC Risk", r2.name, "treatment_notes") != "via agent")
	agent.call("apply_proposal", {"token": prop["token"]})
	ok("apply_proposal writes after confirmation", frappe.db.get_value("GRC Risk", r2.name, "treatment_notes") == "via agent")
	try:
		agent.call("apply_proposal", {"token": prop["token"]})
		ok("token is single-use", False)
	except frappe.ValidationError:
		ok("token is single-use", True)

	# ── Scheduler jobs run clean
	from alphax_grc_suite import tasks

	tasks.daily_housekeeping()
	tasks.daily_reminders()
	tasks.incident_deadlines()
	tasks.weekly_digest()
	ok("scheduled jobs ran", True)

	# ── Importer
	f = frappe.get_doc({"doctype": "File", "file_name": "reqs.csv", "is_private": 1,
		"content": "ref_id,title,parent_ref,level,is_group\nX,Group,,Domain,1\nX-1,Child one,X,Control,0\nX-2,Child two,X,Control,0\n"}).insert()
	code = "TEST-" + frappe.generate_hash(length=6)
	fw = frappe.get_doc({"doctype": "GRC Framework", "framework_code": code, "title": "Test"}).insert()
	from alphax_grc_suite.api.importer import import_requirements

	out = import_requirements(fw.name, f.file_url)
	ok("requirements import", out["created"] == 3 and frappe.db.get_value("GRC Requirement", f"{code} X-1", "parent_requirement") == f"{code} X")

	_run_v11(analyst, manager)


def _run_v11(analyst, manager):
	from frappe.utils import add_days, getdate, nowdate

	print("\n-- v1.1 --")
	# CVSS
	from alphax_grc_suite.utils.cvss import base_score

	ok("CVSS 9.8 critical vector", base_score("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H") == 9.8)
	ok("CVSS 10.0 scope changed", base_score("CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:C/C:H/I:H/A:H") == 10.0)
	ok("CVSS 5.4 medium vector", base_score("CVSS:3.1/AV:N/AC:L/PR:L/UI:N/S:U/C:L/I:L/A:N") == 5.4)
	ok("CVSS 6.1 reflected XSS vector", base_score("CVSS:3.1/AV:N/AC:L/PR:N/UI:R/S:C/C:L/I:L/A:N") == 6.1)
	v = frappe.get_doc({"doctype": "GRC Vulnerability", "title": "VPN RCE", "cvss_vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"}).insert()
	ok("vulnerability severity from CVSS + SLA due", v.severity == "Critical" and v.cvss_score == 9.8 and v.due_date)

	# Finding priority
	f1 = frappe.get_doc({"doctype": "GRC Finding", "title": "Public admin panel", "severity": "Critical", "exposure": "Internet Facing",
		"data_sensitivity": "Top Secret", "remediation_effort": "Low", "cost_band": "Free", "due_date": add_days(nowdate(), -3)}).insert()
	f2 = frappe.get_doc({"doctype": "GRC Finding", "title": "Typo in procedure", "severity": "Low", "cost_band": "Free"}).insert()
	ok("priority Immediate for exposed critical", f1.priority_band == "Immediate", f1.priority_basis)
	ok("priority Monitor for low internal", f2.priority_band == "Monitor", f2.priority_score)
	ok("finding opening recorded in ledger", frappe.db.exists("GRC Ledger Entry", {"reference_name": f1.name, "event_type": "Finding Opened"}))

	# Category appetite
	r = frappe.get_doc({"doctype": "GRC Risk", "title": "Payment fraud via vendor master", "category": "Fraud", "risk_owner": analyst,
		"inherent_likelihood": "Unlikely", "inherent_impact": "Minor"}).insert()
	ok("category appetite applied (Fraud = Zero -> 2)", r.appetite_threshold == 2 and r.within_appetite == 0, r.residual_score)

	# Ledger integrity
	from alphax_grc_suite.utils.ledger import verify_chain

	ok("ledger hash chain verifies", verify_chain()["ok"], verify_chain())
	last = frappe.get_all("GRC Ledger Entry", order_by="creation desc", limit=1, pluck="name")[0]
	try:
		d = frappe.get_doc("GRC Ledger Entry", last)
		d.summary = "tampered"
		d.save(ignore_permissions=True)
		ok("ledger entries cannot be edited", False)
	except frappe.PermissionError:
		ok("ledger entries cannot be edited", True)
	original = frappe.db.get_value("GRC Ledger Entry", last, "summary")
	frappe.db.set_value("GRC Ledger Entry", last, "summary", "tampered at DB level", update_modified=False)
	ok("DB-level tampering detected", not verify_chain()["ok"])
	frappe.db.set_value("GRC Ledger Entry", last, "summary", original, update_modified=False)
	ok("chain verifies again once restored", verify_chain()["ok"])

	# Exceptions suppress known violations
	from alphax_grc_suite.monitoring.runner import execute

	run = execute("CHK-GRC-RESIDENCY")
	ok("residency check fails before exception", run.status == "Fail")
	exc = frappe.get_doc({"doctype": "GRC Exception", "title": "CRM migration to KSA region in progress", "exception_type": "Temporary Deviation",
		"check": "CHK-GRC-RESIDENCY", "suppress_values": "AST-CRM", "valid_until": add_days(nowdate(), 60),
		"requested_by": analyst, "justification": "Migration contracted; completes next quarter"}).insert()
	frappe.set_user(manager)
	exc.reload()
	exc.submit()
	frappe.set_user("Administrator")
	run = execute("CHK-GRC-RESIDENCY")
	ok("approved exception suppresses the violation", run.status == "Pass" and "suppressed" in run.message, run.message)

	# Simulator
	from alphax_grc_suite.api.simulator import simulate

	sims = simulate()
	ok("simulator returns 4 scenarios", len(sims) == 4)
	top = simulate(scenario="top_5")
	ok("top-5 scenario reduces exposure", top["exposure_after"] < top["exposure_before"], f"{top['exposure_before']}->{top['exposure_after']}")
	custom = simulate(findings=[f1.name])
	ok("custom selection simulated", custom["selected"] and custom["selected"][0]["name"] == f1.name)

	# Narrative maturity
	c = frappe.get_doc("GRC Control", "AXC-IAM-01")
	c.implementation_narrative = ("The IT Security Manager runs a quarterly user access review for all users of ERPNext and Entra ID in production. "
		"Access requests are approved in the ServiceDesk workflow by the system owner before the administrator grants them. "
		"Review results and sign-off are recorded in a signed report retained in the GRC evidence library, and revocations are ticketed.")
	c.save()
	ok("narrative scored 4+ when who/how/when/where/evidence present", c.narrative_score >= 4, c.narrative_score)
	c2 = frappe.get_doc("GRC Control", "AXC-PHY-01")
	ok("empty narrative scores 0 with guidance", c2.narrative_score == 0 or not c2.implementation_narrative)

	# Sampling
	csv_rows = "user,role\n" + "\n".join(f"user{i}@x.sa,Clerk" for i in range(100))
	pf = frappe.get_doc({"doctype": "File", "file_name": "pop.csv", "is_private": 1, "content": csv_rows}).insert()
	t = frappe.get_doc({"doctype": "GRC Control Test", "control": "AXC-IAM-01", "test_type": "Operating Effectiveness",
		"population_file": pf.file_url}).insert()
	res = t.generate_sample(seed="AXSEED1")
	keys1 = [s.item_key for s in t.samples]
	t.generate_sample(seed="AXSEED1")
	ok("sample reproducible from seed", keys1 == [s.item_key for s in t.samples] and res["population"] == 100, keys1)
	ok("suggested size from control frequency (Quarterly=2)", t.suggested_sample == 2, t.suggested_sample)
	t.generate_sample(size=8, seed="AXSEED2")
	t.result = "Pass"
	try:
		t.submit()
		ok("cannot submit with untested samples", False)
	except frappe.ValidationError:
		ok("cannot submit with untested samples", True)
	t.reload()
	for i, srow in enumerate(t.samples):
		srow.result = "Exception" if i == 0 else "Pass"
	t.result = "Pass with Exceptions"
	t.save()
	t.submit()
	ok("sample exceptions roll into test", t.exceptions == 1 and t.sample_size == 8)

	# Evidence pre-review (deterministic + mocked AI)
	from alphax_grc_suite.api import evidence_review

	ef = frappe.get_doc({"doctype": "File", "file_name": "access_review.txt", "is_private": 1, "content": "Q3 review signed by IT manager"}).insert()
	e1 = frappe.get_doc({"doctype": "GRC Evidence", "title": "Q3 access review", "control": "AXC-IAM-01", "attachment": ef.file_url,
		"evidence_type": "Document"}).insert()
	e2 = frappe.get_doc({"doctype": "GRC Evidence", "title": "Q4 access review", "control": "AXC-IAM-02", "attachment": ef.file_url,
		"evidence_type": "Document"}).insert()
	out = evidence_review.run_pre_review(e2.name)
	ok("duplicate evidence file detected", out["status"] == "Gaps Found" and e1.name in out["notes"])
	frappe.db.set_single_value("GRC Settings", {"ai_review_enabled": 1, "ai_base_url": "http://mock", "ai_model": "mock"})
	frappe.clear_document_cache("GRC Settings", "GRC Settings")
	real = evidence_review._call_llm
	evidence_review._call_llm = lambda messages: json.dumps({"verdict": "GAPS_FOUND", "summary": "Review lacks sign-off date",
		"gaps": [{"rule": "R6", "severity": "MEDIUM", "detail": "Approval date not visible"}]})
	try:
		out = evidence_review.run_pre_review(e1.name)
	finally:
		evidence_review._call_llm = real
		frappe.db.set_single_value("GRC Settings", "ai_review_enabled", 0)
		frappe.clear_document_cache("GRC Settings", "GRC Settings")
	ok("AI pre-review gaps recorded (advisory only)", out["status"] == "Gaps Found" and "R6" in out["notes"]
		and frappe.db.get_value("GRC Evidence", e1.name, "review_status") == "Pending Review")

	# Change assessment
	ch = frappe.get_doc({"doctype": "GRC Change Assessment", "title": "Move ERP login to SSO", "auth_change": 1,
		"assets": [{"asset": "AST-ERP"}], "planned_date": nowdate()}).insert()
	ok("change classified Significant with impacted controls", ch.significance == "Significant" and "AXC-IAM-03" in ch.impacted_controls
		and ch.impacted_risks, ch.impacted_controls)
	ok("reassessment actions created", ch.create_reassessment_actions() >= 3)

	# Exercise
	ex = frappe.get_doc({"doctype": "GRC Exercise", "title": "Q1 tabletop", "scenario": "Personal data breach (PDPL)",
		"exercise_date": nowdate(), "facilitator": analyst,
		"observations": [{"observation": "No template for SDAIA notification", "severity": "High"}]}).insert()
	ok("exercise script filled from scenario", "SDAIA" in (ex.script or ""))
	ok("exercise observations raise findings", ex.raise_findings() == 1)

	# Obligation roll-forward and calendar
	ob = frappe.get_doc("GRC Recurring Obligation", {"title": "Quarterly user access review"})
	before = ob.next_due
	ob.mark_done()
	ok("obligation rolls to next quarter", getdate(ob.next_due) > getdate(before))
	from alphax_grc_suite.grc_compliance.report.grc_compliance_calendar.grc_compliance_calendar import collect

	ok("compliance calendar aggregates sources", len({r["kind"] for r in collect(400)}) >= 3)

	# Escalation
	a = frappe.get_doc({"doctype": "GRC Action", "title": "Overdue fix", "action_owner": analyst, "due_date": add_days(nowdate(), -30)}).insert()
	from alphax_grc_suite import tasks

	tasks.escalate_overdue()
	ok("30-day overdue action escalated to level 2", frappe.db.get_value("GRC Action", a.name, "escalation_level") == 2)
	tasks.expire_exceptions_and_acceptances()
	tasks.obligation_reminders()

	# Agent v1.1 tools
	from alphax_grc_suite.api import agent

	ok("agent cvss tool", agent.call("cvss_score", {"vector": "CVSS:3.1/AV:N/AC:L/PR:N/UI:N/S:U/C:H/I:H/A:H"})["severity"] == "Critical")
	ok("agent calendar + simulator tools", agent.call("compliance_calendar", {"days": 60}) is not None and agent.call("simulate_remediation", {}))

	from frappe.desk.query_report import run as run_report

	for rep in ("GRC Compliance Calendar", "GRC Decision Ledger"):
		ok(f"report {rep}", run_report(rep, filters={}).get("result") is not None)

	_run_v12(analyst, manager)


def _run_v12(analyst, manager):
	from frappe.utils import nowdate

	print("\n-- v1.2 --")
	expected = {"ISO-22301-2019": 36, "ISO-42001-2023": 38, "EU-GDPR": 43, "SAMA-CSF-1.0": 36}
	for fw, n in expected.items():
		ok(f"catalog {fw} has {n} assessable requirements", frappe.db.count("GRC Requirement", {"framework": fw, "is_group": 0}) == n,
			frappe.db.count("GRC Requirement", {"framework": fw, "is_group": 0}))
	ok("ISO 22301 uses 2019 numbering (8.4.5 Recovery)", frappe.db.get_value("GRC Requirement", "ISO-22301-2019 8.4.5", "title") == "Recovery")
	from frappe.desk.query_report import run as run_report

	for fw in expected:
		res = run_report("GRC Framework Coverage", filters={"framework": fw, "only_gaps": 0})
		gaps = [r for r in res["result"] if isinstance(r, dict) and r.get("state") == "Not covered"]
		ok(f"{fw} fully covered by AlphaX controls", not gaps, [g["ref_id"] for g in gaps][:5])
	ok("new AI and BIA controls seeded", all(frappe.db.exists("GRC Control", c) for c in ("AXC-AI-01", "AXC-AI-02", "AXC-BCM-02")))

	# Quantification
	risk = frappe.db.get_value("GRC Risk", {"title": "Ransomware encrypts ERP and backups"})
	ls = frappe.get_doc({"doctype": "GRC Loss Scenario", "scenario_name": "Ransomware outage of ERP", "risk": risk,
		"contact_frequency": 24, "probability_of_action": 25, "threat_capability": "High",
		"loss_min": 200000, "loss_most_likely": 1500000, "loss_max": 12000000,
		"treatment_description": "Immutable backups + EDR", "treatment_cost": 250000, "treated_strength": "Very High"}).insert()
	ok("control strength derived from linked risk controls", ls.derived_effectiveness > 0, f"{ls.derived_effectiveness}% -> {ls.control_strength}")
	ok("simulation produced ALE and percentiles", 0 < ls.ale_p50 <= ls.ale_p90 <= ls.ale_p95 and ls.ale_mean > 0,
		f"ALE {ls.ale_mean:,.0f} P90 {ls.ale_p90:,.0f}")
	first = ls.ale_mean
	ls.save()
	ok("simulation reproducible on re-save", ls.ale_mean == first)
	ok("treatment ROSI computed", ls.treated_ale_mean <= ls.ale_mean and ls.risk_reduction >= 0, f"reduction {ls.risk_reduction:,.0f} ROSI {ls.rosi}%")
	weak = frappe.get_doc({"doctype": "GRC Loss Scenario", "scenario_name": "Weak controls", "strength_source": "Manual",
		"control_strength": "Low", "threat_capability": "High", "contact_frequency": 12, "probability_of_action": 50,
		"loss_min": 100000, "loss_most_likely": 500000, "loss_max": 2000000, "treatment_cost": 200000, "treated_strength": "High"}).insert()
	ok("stronger treatment lowers loss and gives positive ROSI", weak.treated_ale_mean < weak.ale_mean and weak.rosi > 0,
		f"{weak.ale_mean:,.0f} -> {weak.treated_ale_mean:,.0f}, ROSI {weak.rosi}%")
	same = frappe.get_doc({"doctype": "GRC Loss Scenario", "scenario_name": "No-op treatment", "strength_source": "Manual",
		"control_strength": "High", "threat_capability": "High", "contact_frequency": 12, "probability_of_action": 50,
		"loss_min": 100000, "loss_most_likely": 500000, "loss_max": 2000000, "treatment_cost": 50000, "treated_strength": "Medium"}).insert()
	ok("weaker 'treatment' shows zero reduction, never negative", same.risk_reduction == 0, same.risk_reduction)
	ok("risk carries quantified ALE", frappe.db.get_value("GRC Risk", risk, "annual_loss_expectancy") == ls.ale_mean)
	manual = frappe.get_doc({"doctype": "GRC Loss Scenario", "scenario_name": "Manual", "strength_source": "Manual",
		"control_strength": "Very High", "threat_capability": "Low", "contact_frequency": 10, "probability_of_action": 10,
		"loss_min": 1000, "loss_most_likely": 2000, "loss_max": 3000}).insert()
	ok("strong controls vs weak threat -> tiny vulnerability", manual.vulnerability < 2, manual.vulnerability)

	# BIA
	frappe.db.set_value("GRC Asset", "AST-ERP", {"rto_hours": 8, "rpo_hours": 24})
	bia = frappe.get_doc({"doctype": "GRC Business Impact Analysis", "process_name": "Order to cash", "process_owner": analyst,
		"mtpd_hours": 24, "rto_hours": 4, "rpo_hours": 1, "impact_24h": "Major",
		"dependencies": [{"asset": "AST-ERP", "dependency_type": "Application"}, {"asset": "AST-WMS", "dependency_type": "Application"}]}).insert()
	ok("BIA criticality from RTO", bia.criticality == "Critical")
	ok("dependency gaps detected (RTO/RPO and missing RTO)", bia.gap_count == 2, [d.gap_note for d in bia.dependencies])
	try:
		frappe.get_doc({"doctype": "GRC Business Impact Analysis", "process_name": "x", "mtpd_hours": 4, "rto_hours": 8, "rpo_hours": 1}).insert()
		ok("RTO above MTPD rejected", False)
	except frappe.ValidationError:
		ok("RTO above MTPD rejected", True)
	ok("gap findings raised", bia.raise_gap_findings() == 2)
	bia.status = "Approved"
	bia.save()
	from alphax_grc_suite.monitoring.runner import execute

	ok("dependency-gap check fails on approved BIA with gaps", execute("CHK-BCM-GAPS").status == "Fail")

	# DPIA
	ropa = frappe.get_doc({"doctype": "GRC Processing Activity", "activity_name": "Customer biometrics", "purpose": "Branch access",
		"legal_basis": "Consent", "sensitive_data": 1}).insert()
	dp = frappe.get_doc({"doctype": "GRC DPIA", "title": "Biometric access DPIA", "processing_activity": ropa.name,
		"necessity": "Physical security of vaults", "likelihood": "Likely", "impact": "Severe",
		"residual_likelihood": "Possible", "residual_impact": "Major", "decision": "Proceed with Conditions",
		"conditions": "On-device templates only"}).insert()
	ok("DPIA high residual requires prior consultation", dp.prior_consultation_required == 1, dp.residual_rating)
	dp.status = "Completed"
	try:
		dp.save()
		ok("DPIA cannot complete without DPO", False)
	except frappe.ValidationError:
		ok("DPIA cannot complete without DPO", True)
	dp.reload()
	dp.status = "Completed"
	dp.dpo_consulted = 1
	dp.save()
	ok("DPIA completion updates RoPA and ledger", frappe.db.get_value("GRC Processing Activity", ropa.name, "dpia_status") == "Completed"
		and frappe.db.exists("GRC Ledger Entry", {"reference_name": dp.name, "event_type": "DPIA Decided"}))

	# Recent-record check
	fresh = frappe.get_doc({"doctype": "GRC Check", "check_code": "CHK-FRESH-" + frappe.generate_hash(length=5), "title": "Evidence filed daily",
		"check_type": "Recent Record", "target_doctype": "GRC Evidence", "date_field": "creation", "tolerance_days": 1, "min_count": 1}).insert()
	ok("recent-record check passes when records exist", execute(fresh.name).status == "Pass")
	fresh.filters_json = '[["title","=","no-such-evidence"]]'
	fresh.save()
	ok("recent-record check fails when nothing recent", execute(fresh.name).status == "Fail")

	# KPI, snapshot, cockpit, board pack, report, ledger
	kpi = frappe.get_doc({"doctype": "GRC KRI", "kri_name": "Patch compliance %", "indicator_type": "KPI", "direction": "Lower is Worse",
		"amber_threshold": 90, "red_threshold": 80, "target_value": 95, "readings": [{"reading_date": nowdate(), "value": 85}]}).insert()
	ok("KPI status from thresholds", kpi.current_status == "Amber")
	from alphax_grc_suite import tasks

	tasks.posture_snapshot()
	tasks.posture_snapshot()
	ok("one posture snapshot per day", frappe.db.count("GRC Posture Snapshot", {"snapshot_date": nowdate()}) == 1)
	from alphax_grc_suite.api.cockpit import cockpit_data

	cd = cockpit_data()
	ok("cockpit shows trend and quantified risk", cd["trend"] and cd["quantified"]["total_ale"] > 0)
	ok("quantified risk report", run_report("GRC Quantified Risk", filters={}).get("result"))
	mr = frappe.get_doc({"doctype": "GRC Management Review", "title": "Board Q4", "meeting_date": nowdate(), "decisions": "<p>Fund EDR</p>"}).insert()
	mr.pull_inputs()
	html = frappe.get_print("GRC Management Review", mr.name, "GRC Board Pack")
	ok("board pack renders with indicators", "Board GRC Pack" in html and "Framework readiness" in html)
	ok("policy publication recorded in ledger", frappe.db.exists("GRC Ledger Entry", {"event_type": "Policy Published"}))
	from alphax_grc_suite.utils.ledger import verify_chain

	ok("ledger still verifies after v1.2 events", verify_chain()["ok"])


def run_permissions():
	"""Role behaviour checks; always rolled back."""
	frappe.flags.mute_emails = True
	real_commit = _no_commit()
	try:
		_perm()
	except Exception as e:
		ok(f"permission suite aborted by unexpected {type(e).__name__}: {e}", False)
	finally:
		frappe.db.commit = real_commit
		passed = sum(1 for r in RESULTS if r[1])
		print(f"\n{passed}/{len(RESULTS)} checks passed")
		frappe.set_user("Administrator")
		frappe.db.rollback()
	if passed != len(RESULTS):
		raise SystemExit(1)


def _perm():
	frappe.set_user("Administrator")
	analyst = _user("analyst2@grc.test", ["GRC Analyst"])
	viewer = _user("viewer@grc.test", ["GRC Viewer"])
	staff = _user("staff@grc.test", ["Employee"]) if frappe.db.exists("Role", "Employee") else _user("staff@grc.test", ["Desk User"])
	other = _user("staff2@grc.test", ["Desk User"] if frappe.db.exists("Role", "Desk User") else ["Employee"])
	p = frappe.get_doc("GRC Policy", {"policy_code": "POL-AUP"})
	p.db_set("status", "Published")
	p.reload()
	p.launch_acknowledgements("all")

	from alphax_grc_suite.api.cockpit import cockpit_data

	frappe.set_user(analyst)
	ok("analyst opens cockpit", cockpit_data()["kpis"] is not None)
	r = frappe.get_doc({"doctype": "GRC Risk", "title": "Analyst risk", "risk_owner": analyst,
		"inherent_likelihood": "Likely", "inherent_impact": "Major"}).insert()
	ok("analyst creates risk", r.inherent_score == 16)
	try:
		r.delete()
		ok("analyst cannot delete risk", False)
	except frappe.PermissionError:
		ok("analyst cannot delete risk", True)

	frappe.set_user(viewer)
	ok("viewer reads risks", len(frappe.get_list("GRC Risk", limit=5)) >= 1)
	try:
		frappe.get_doc({"doctype": "GRC Risk", "title": "x", "risk_owner": viewer, "inherent_likelihood": "Rare",
			"inherent_impact": "Minor"}).insert()
		ok("viewer cannot create", False)
	except frappe.PermissionError:
		ok("viewer cannot create", True)

	frappe.set_user(staff)
	frappe.set_user(analyst)
	fh = frappe.get_doc({"doctype": "GRC Finding", "title": "High gap", "severity": "High", "finding_owner": analyst}).insert()
	try:
		fh.status = "Closed"
		fh.save()
		ok("analyst cannot close own High finding", False)
	except frappe.ValidationError:
		ok("analyst cannot close own High finding", True)
	frappe.set_user(staff)
	mine = frappe.get_list("GRC Policy Acknowledgement", fields=["name", "user"])
	ok("staff sees only own acknowledgements", mine and all(m.user == staff for m in mine), len(mine))
	try:
		cockpit_data()
		ok("staff without GRC role blocked from cockpit", False)
	except frappe.PermissionError:
		ok("staff without GRC role blocked from cockpit", True)
	from alphax_grc_suite.grc_governance.doctype.grc_policy.grc_policy import acknowledge, my_pending_acknowledgements

	pend = my_pending_acknowledgements()
	acknowledge(pend[0].name)
	ok("staff acknowledges own policy", frappe.db.get_value("GRC Policy Acknowledgement", pend[0].name, "status") == "Acknowledged")
	theirs = frappe.db.get_value("GRC Policy Acknowledgement", {"user": other, "policy": p.name})
	try:
		acknowledge(theirs)
		ok("staff cannot acknowledge for someone else", False)
	except frappe.PermissionError:
		ok("staff cannot acknowledge for someone else", True)
