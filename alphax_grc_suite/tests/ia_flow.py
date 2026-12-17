"""End-to-end check of the internal audit lifecycle on a real site.
Run:  bench --site <site> execute alphax_grc_suite.tests.ia_flow.run
Creates records tagged [IA-TEST]; safe to run on a test site only."""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import frappe
from frappe.utils import add_days, nowdate

RESULTS = []


def ok(label, cond, detail=""):
	RESULTS.append((bool(cond), label, detail))
	print(("PASS " if cond else "FAIL ") + label + (f"  [{detail}]" if detail and not cond else ""))


def raises(label, fn):
	frappe.db.savepoint("ia_flow")
	try:
		fn()
		ok(label, False, "no error raised")
	except Exception as e:
		frappe.db.rollback(save_point="ia_flow")
		frappe.local.message_log = []
		ok(label, True)
		return str(e)


def _user(email, roles):
	if not frappe.db.exists("User", email):
		u = frappe.get_doc({"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0})
		u.flags.ignore_permissions = True
		u.insert()
	u = frappe.get_doc("User", email)
	u.add_roles(*roles)
	return email


class _Mock(BaseHTTPRequestHandler):
	def log_message(self, *a):
		pass

	def do_POST(self):
		body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
		prompt = body["messages"][-1]["content"]
		if "Rate each risk factor" in prompt:
			out = {"factors": [{"risk_factor": "Fraud risk", "rating": 4, "confidence": "Medium", "evidence": "FND cited"}],
				"data_gaps": ["Change and growth: no strategy data"], "emerging_risks": [], "summary": "ok"}
		elif "observation" in prompt:
			out = {"title": "Approvals bypassed", "condition": "c", "criteria": "k", "cause": "u", "effect": "e", "recommendation": "r",
				"severity": "High", "root_cause_category": "Process", "theme": "approvals"}
		else:
			out = {"objectives": "Assess P2P controls", "scope": "FY2026", "criteria": "Policy", "out_of_scope": "-", "engagement_risks": "SoD"}
		resp = json.dumps({"choices": [{"message": {"content": json.dumps(out)}}], "usage": {"prompt_tokens": 120, "completion_tokens": 40}}).encode()
		self.send_response(200)
		self.send_header("Content-Type", "application/json")
		self.end_headers()
		self.wfile.write(resp)


def run():
	frappe.set_user("Administrator")
	cae = _user("cae@iatest.local", ["Chief Audit Executive", "GRC Manager"])
	mgr = _user("mgr@iatest.local", ["Audit Manager"])
	a1 = _user("aud1@iatest.local", ["Internal Auditor"])
	a2 = _user("aud2@iatest.local", ["Internal Auditor", "Control Owner"])
	# meetings left by earlier runs would shift the committee reporting window
	for m in frappe.get_all("GRC Audit Committee Meeting", filters={"title": ["like", "[IA-TEST]%"]}, pluck="name"):
		frappe.delete_doc("GRC Audit Committee Meeting", m, force=True, ignore_permissions=True)
	frappe.db.commit()

	# 1. Universe ---------------------------------------------------------------------------
	ctrls = frappe.get_all("GRC Control", pluck="name", limit=2, order_by="name")
	name = "[IA-TEST] Procure to Pay"
	if frappe.db.exists("GRC Auditable Entity", name):
		frappe.delete_doc("GRC Auditable Entity", name, force=True)
	ent = frappe.get_doc({"doctype": "GRC Auditable Entity", "entity_name": name, "entity_type": "Process", "entity_owner": a2,
		"control_reliance": "Adequate", "linked_controls": [{"control": c} for c in ctrls]}).insert()
	from alphax_grc_suite.internal_audit import universe

	universe.load_default_factors(ent.name)
	ent.reload()
	for r in ent.risk_factors:
		r.rating, r.evidence, r.confidence = 4, "Prior findings and GL volume", "High"
	ent.risk_factors[0].rating = 5
	ent.save()
	ok("entity scored", ent.inherent_score > 0 and ent.residual_rating in ("High", "Critical", "Medium"), f"{ent.inherent_score}/{ent.residual_score}")
	ok("control reliance reduces residual", ent.residual_score < ent.inherent_score)
	ok("never audited rotation", ent.rotation_status == "Never Audited")
	frappe.set_user(cae)
	universe.approve_rating(ent.name)
	frappe.set_user("Administrator")
	ok("rating approved", frappe.db.get_value("GRC Auditable Entity", ent.name, "rating_approved_by") == cae)

	# 2. Plan ------------------------------------------------------------------------------
	from alphax_grc_suite.internal_audit import planning

	plan = frappe.get_doc({"doctype": "GRC Audit Plan", "title": "[IA-TEST] Plan", "plan_year": 2031, "plan_type": "Annual",
		"available_days": 200, "min_rating": "Low"}).insert()
	res = planning.generate_items(plan.name)
	plan.reload()
	row = next((r for r in plan.items if r.auditable_entity == ent.name), None)
	ok("plan generated from universe", row is not None and res["added"] >= 1, str(res))
	ok("plan rationale recorded", row and "residual" in (row.rationale or ""))
	plan.status = "Under CAE Review"
	plan.save()
	plan.status = "Approved"
	frappe.set_user(a1)
	raises("auditor cannot approve plan", lambda: plan.save())
	frappe.set_user(cae)
	plan = frappe.get_doc("GRC Audit Plan", plan.name)
	plan.status = "Approved"
	plan.save(ignore_permissions=True)
	frappe.set_user("Administrator")
	eng_name = planning.create_engagement(plan.name, row.name)
	plan.reload()
	ok("engagement created from plan", frappe.db.exists("GRC Audit Engagement", eng_name) and plan.status == "In Execution")
	plan.items = [r for r in plan.items if r.name != row.name]
	raises("approved plan change needs a change record", lambda: plan.save())

	# 3. Engagement set-up and launch ------------------------------------------------------
	from alphax_grc_suite.internal_audit import engagement as E

	eng = frappe.get_doc("GRC Audit Engagement", eng_name)
	raises("launch blocked before set-up", lambda: E.launch(eng.name))
	eng = frappe.get_doc("GRC Audit Engagement", eng_name)
	eng.update({"objectives": "Assess P2P", "scope": "FY2026 purchases", "criteria": "Procurement policy", "engagement_risks": "SoD, duplicate payments",
		"letter_issued_on": nowdate(), "budget_hours": 160, "end_date": add_days(nowdate(), 40), "start_date": nowdate()})
	eng.set("team", [{"user": a1, "team_role": "Engagement Lead", "independence_confirmed": 1, "hours_planned": 80},
		{"user": mgr, "team_role": "Reviewer", "independence_confirmed": 1, "hours_planned": 20}])
	eng.save()
	wp = E.build_work_programme(eng.name)
	ok("work programme built", wp["procedures"] >= 2 and wp["evidence_requests"] >= 1, str(wp))
	raises("launch blocked without CAE approval", lambda: E.launch(eng.name))
	frappe.set_user(cae)
	E.approve_launch(eng.name)
	frappe.set_user("Administrator")
	E.launch(eng.name)
	ok("engagement launched", frappe.db.get_value("GRC Audit Engagement", eng.name, "status") == "Fieldwork")

	# 4. Fieldwork ---------------------------------------------------------------------------
	from alphax_grc_suite.internal_audit import sampling
	from alphax_grc_suite.internal_audit import workpaper as W

	proc = frappe.get_doc("GRC Audit Procedure", {"engagement": eng.name, "procedure_type": "Test of Operating Effectiveness"})
	proc.update({"sampling_method": "Statistical - Attribute", "confidence_level": "95", "tolerable_rate": 5, "expected_rate": 0, "population": 5000})
	proc.save()
	s = sampling.calculate(proc.name)
	ok("attribute sample size 95/5/0 = 60", s["sample_size"] == 60, str(s))
	wpn = W.from_procedure(proc.name)
	w = frappe.get_doc("GRC Audit Workpaper", wpn)
	w.update({"objective": "Test approvals", "source_of_information": "ERP PO report", "results": "<p>3 exceptions</p>",
		"conclusion": "Exceptions Noted", "conclusion_note": "3 POs approved by requester", "reviewer": mgr, "prepared_by": a1})
	w.append("evidence", {"description": "PO listing", "tickmark": "Inspected"})
	w.save()
	ok("workpaper completeness 100%", w.qa_completeness == 100, w.qa_gaps)
	frappe.set_user(a1)
	W.submit_for_review(w.name)
	raises("preparer cannot sign off", lambda: W.sign_off(w.name))
	frappe.set_user(mgr)
	w = frappe.get_doc("GRC Audit Workpaper", wpn)
	w.append("review_notes", {"note": "Attach approval matrix"})
	w.save(ignore_permissions=True)
	raises("cannot sign off with open notes", lambda: W.sign_off(w.name))
	w = frappe.get_doc("GRC Audit Workpaper", wpn)
	w.review_notes[0].response, w.review_notes[0].note_status = "Attached", "Cleared"
	w.save(ignore_permissions=True)
	W.sign_off(w.name)
	frappe.set_user("Administrator")
	w = frappe.get_doc("GRC Audit Workpaper", wpn)
	ok("workpaper signed off", w.status == "Signed Off" and w.signed_off_by == mgr)
	w.objective = "changed"
	raises("signed-off workpaper is locked", lambda: w.save())

	# 5. Finding and action -----------------------------------------------------------------
	f = frappe.get_doc({"doctype": "GRC Finding", "title": "[IA-TEST] POs approved by requester", "severity": "High", "source_type": "Audit",
		"source_doctype": "GRC Audit Engagement", "source_name": eng.name, "procedure": proc.name, "condition": "3 of 60 POs",
		"criteria": "Policy 4.2", "cause": "No system SoD", "effect": "Unauthorised spend", "recommendation": "Enforce SoD in ERP",
		"theme": "segregation of duties", "root_cause_category": "Technology", "finding_owner": a2}).insert()
	ok("finding linked to engagement and entity", f.engagement == eng.name and f.auditable_entity == ent.name)
	ok("high finding flags entity for re-rating", frappe.db.get_value("GRC Auditable Entity", ent.name, "rerate_required") == 1)
	act = frappe.get_doc({"doctype": "GRC Action", "title": "Configure SoD rule", "reference_doctype": "GRC Finding", "reference_name": f.name,
		"action_owner": a2, "due_date": add_days(nowdate(), 30)}).insert()

	# 6. Report -----------------------------------------------------------------------------
	from alphax_grc_suite.internal_audit import reporting as R

	rep = frappe.get_doc({"doctype": "GRC Audit Report", "engagement": eng.name, "title": "[IA-TEST] P2P report"}).insert()
	R.pull_findings(rep.name)
	rep.reload()
	ok("report pulled findings", len(rep.findings) == 1 and rep.high_count == 1)
	rep.update({"overall_rating": "Needs Major Improvement", "conclusion": "<p>Controls need work</p>"})
	rep.save()
	R.send_for_review(rep.name)
	frappe.set_user(a1)
	raises("auditor cannot approve report", lambda: R.cae_approve(rep.name))
	frappe.set_user(mgr)
	R.manager_review(rep.name)
	frappe.set_user(cae)
	R.cae_approve(rep.name)
	res = R.issue(rep.name)
	frappe.set_user("Administrator")
	ok("report issued", res["status"] == "Issued")
	ok("engagement moved to follow-up", frappe.db.get_value("GRC Audit Engagement", eng.name, "status") == "Follow-up")
	ok("finding now Action Planned", frappe.db.get_value("GRC Finding", f.name, "status") == "Action Planned")

	# 7. Follow-up --------------------------------------------------------------------------
	act = frappe.get_doc("GRC Action", act.name)
	act.status = "Closed"
	raises("closure needs verified evidence", lambda: act.save())
	act = frappe.get_doc("GRC Action", act.name)
	act.due_date = add_days(nowdate(), 60)
	raises("extension needs a reason", lambda: act.save())
	act = frappe.get_doc("GRC Action", act.name)
	act.update({"due_date": add_days(nowdate(), 60), "extension_reason": "Vendor patch"})
	act.save()
	ok("extension counted", act.extension_count == 1 and str(act.original_due_date) != str(act.due_date))
	act.update({"closure_evidence_review": "Sufficient", "closure_recommendation": "Close", "recommendation_reason": "SoD rule seen working",
		"verified_by": mgr, "completion_notes": "SoD rule configured in ERP", "status": "Closed"})
	act.save()
	ok("action closed on verified evidence", frappe.db.get_value("GRC Action", act.name, "status") == "Closed")

	# 8. QA review --------------------------------------------------------------------------
	qa = frappe.get_doc({"doctype": "GRC QA Review", "review_type": "Engagement Review - Post-issue", "engagement": eng.name}).insert()
	auto = {l.standard: l.auto_result for l in qa.lines}
	ok("QA ran automated GIAS tests", len(qa.lines) >= 15 and auto.get("13.1") == "Conforms" and auto.get("14.3") == "Conforms", json.dumps(auto))
	ok("QA conformance score computed", qa.conformance_score > 50, qa.conformance_score)

	# 9. Monitoring -------------------------------------------------------------------------
	chk = frappe.get_all("GRC Check", pluck="name", limit=1)[0]
	frappe.get_doc({"doctype": "GRC Check Run", "check": chk, "run_on": frappe.utils.now_datetime(), "status": "Fail", "violations": 3,
		"details": json.dumps({"records": ["A", "B", "C"]})}).insert(ignore_permissions=True)
	alert = frappe.get_all("GRC Monitoring Alert", filters={"check": chk}, pluck="name", order_by="creation desc")
	ok("failed check raised an alert", bool(alert))
	from alphax_grc_suite.internal_audit import monitoring as Mo

	fn = Mo.raise_observation(alert[0])
	ok("alert raised draft observation", frappe.db.get_value("GRC Finding", fn, "is_draft_observation") == 1)
	al = frappe.get_doc("GRC Monitoring Alert", alert[0])
	al.status = "Closed"
	raises("alert cannot close unclassified", lambda: al.save())

	# 10. Committee -------------------------------------------------------------------------
	from alphax_grc_suite.internal_audit import committee as C

	m = frappe.get_doc({"doctype": "GRC Audit Committee Meeting", "title": "[IA-TEST] Q1", "meeting_date": add_days(nowdate(), 5)}).insert()
	snap = C.build_pack(m.name)
	m.reload()
	ok("committee pack built from live data", m.reports_issued >= 1 and "Thematic" in (m.pack_body or ""), json.dumps(snap, default=str)[:200])
	m.status = "Held"
	raises("meeting cannot be held on an unapproved pack", lambda: m.save())
	frappe.set_user(cae)
	C.approve_pack(m.name)
	frappe.set_user("Administrator")
	m = frappe.get_doc("GRC Audit Committee Meeting", m.name)
	m.append("decisions", {"item_type": "Action", "description": "Report on SoD remediation", "owner_user": cae, "due_date": add_days(nowdate(), 90)})
	m.save()
	ok("committee actions created", C.create_actions(m.name) == 1)

	# 11. Self-assessment -------------------------------------------------------------------
	from alphax_grc_suite.internal_audit import csa

	tpl = frappe.get_all("GRC Assessment Template", pluck="name", limit=1)[0]
	camp = frappe.get_doc({"doctype": "GRC Self Assessment", "title": "[IA-TEST] CSA", "template": tpl,
		"participants": [{"user": a2, "auditable_entity": ent.name}]}).insert()
	ok("CSA launched", csa.launch(camp.name) == 1)
	resp = frappe.get_doc("GRC Self Assessment Response", {"campaign": camp.name})
	for i, a in enumerate(resp.answers):
		a.answer = "Yes" if i % 2 == 0 else "Partially"
	resp.consent_given = 1
	resp.status = "Submitted"
	resp.save()
	ok("CSA scored and fed to entity", resp.score_pct > 0 and frappe.db.get_value("GRC Auditable Entity", ent.name, "self_assessment_score") == resp.score_pct)

	# 12. Analytics -------------------------------------------------------------------------
	from alphax_grc_suite.internal_audit import analytics

	an = frappe.get_doc({"doctype": "GRC Audit Analytic", "title": "[IA-TEST] draft controls", "source_doctype": "GRC Control",
		"test_type": "Exception Filter", "exception_filters": json.dumps({"status": "Draft"}), "date_field": "", "amount_field": ""}).insert()
	r = analytics.run_analytic(an.name)
	ok("analytic exception filter ran", r["population"] >= r["exceptions"] >= 1, str(r))
	bn = frappe.get_doc({"doctype": "GRC Audit Analytic", "title": "[IA-TEST] benford", "source_doctype": "GRC Requirement",
		"test_type": "Benford First Digit", "amount_field": "sequence", "date_field": ""}).insert()
	r = analytics.run_analytic(bn.name)
	ok("Benford test ran", "MAD" in (r["conformity"] or ""), str(r))
	bad = frappe.get_doc({"doctype": "GRC Audit Analytic", "title": "[IA-TEST] bad", "source_doctype": "GRC Control", "test_type": "Exception Filter",
		"exception_filters": json.dumps({"not_a_field": 1}), "date_field": "", "amount_field": ""}).insert()
	raises("analytic rejects unknown fields", lambda: analytics.run_analytic(bad.name))
	bad2 = frappe.get_doc({"doctype": "GRC Audit Analytic", "title": "[IA-TEST] user", "source_doctype": "User", "test_type": "Exception Filter",
		"exception_filters": json.dumps({"enabled": 1}), "date_field": "", "amount_field": ""}).insert()
	raises("analytic blocks sensitive doctypes", lambda: analytics.run_analytic(bad2.name))

	# 13. AI gateway against a mock OpenAI-compatible endpoint -----------------------------
	srv = HTTPServer(("127.0.0.1", 18765), _Mock)
	threading.Thread(target=srv.serve_forever, daemon=True).start()
	if not frappe.db.exists("GRC AI Provider", "[IA-TEST] mock"):
		frappe.get_doc({"doctype": "GRC AI Provider", "provider_name": "[IA-TEST] mock", "provider_type": "OpenAI-Compatible",
			"base_url": "http://127.0.0.1:18765/v1", "model": "mock", "api_key": "x", "max_classification": "Internal", "is_default": 1}).insert()
	frappe.db.set_value("GRC AI Provider", "[IA-TEST] mock", {"max_classification": "Internal", "is_default": 1, "enabled": 1})
	frappe.db.commit()
	from alphax_grc_suite.internal_audit import ai_api

	raises("classification guard refuses Confidential on an Internal-only provider", lambda: ai_api.run("entity_risk_rating", "GRC Auditable Entity", ent.name))
	frappe.db.set_value("GRC AI Provider", "[IA-TEST] mock", "max_classification", "Confidential")
	frappe.db.commit()
	out = ai_api.run("entity_risk_rating", "GRC Auditable Entity", ent.name)
	ok("AI skill returns parsed draft", out["data"] and out["data"]["factors"][0]["rating"] == 4, str(out)[:200])
	inv = frappe.get_doc("GRC AI Invocation", out["invocation"])
	ok("AI invocation logged with tokens", inv.status == "Success" and inv.input_tokens == 120 and inv.review_status == "Draft")
	ai_api.review(inv.name, "Accepted", "fine")
	ok("auditor checkpoint recorded", frappe.db.get_value("GRC AI Invocation", inv.name, "review_status") == "Accepted")
	out = ai_api.run("finding_draft", "GRC Audit Procedure", proc.name)
	ok("finding draft skill works", out["data"].get("severity") == "High")
	srv.shutdown()

	# 14. Reports ---------------------------------------------------------------------------
	for rpt in ("GRC Audit Universe Coverage", "GRC Finding Themes", "GRC Action Closure Rate", "GRC GIAS Conformance", "GRC Document Archive"):
		from frappe.desk.query_report import run as run_report

		try:
			data = run_report(rpt, filters={})
			ok(f"report {rpt} runs", data is not None and "result" in data)
		except Exception as e:
			ok(f"report {rpt} runs", False, str(e)[:200])

	frappe.db.commit()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"\n{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] + " " + str(r[2]) for r in RESULTS if not r[0]]}
