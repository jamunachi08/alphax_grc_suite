# Copyright (c) 2026, Neotec Integrated Solutions
"""2.13 AI automations: triggers, conditions, guardrails, suggestions, auto-apply and undo, learning and auto-pause,
scheduled reviews, digest, proposed actions. Uses a mock OpenAI-compatible provider.
Run: bench --site <site> execute alphax_grc_suite.tests.v213_flow.run"""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import frappe
from frappe.utils import add_days, nowdate

from alphax_grc_suite.tests.ia_flow import RESULTS, ok, raises

PORT = 18769
SEEN = []


def _reply(prompt):
	if "Triage this newly reported incident" in prompt:
		return {"incident_type": "Personal Data Breach", "severity": "Catastrophic", "personal_data_involved": True, "regulator_notify_required": "yes",
			"data_categories": "Contact, Identity number", "urgent": True, "advice_html": "<p>Isolate the mailbox.</p><script>x</script>",
			"confidence": 88, "summary": "Likely a notifiable PDPL breach.", "rationale": "Customer IDs were emailed outside."}
	if "Complete this newly identified risk" in prompt:
		return {"cause": "Weak vendor vetting", "event": "Supplier data leak", "consequence": "Regulatory fine", "treatment": "Mitigate",
			"title_ar": "تسرب بيانات المورد", "treatment_notes": "Add DPA", "inherent_likelihood": "No Such Level", "confidence": 92, "summary": "Completed.", "rationale": "r"}
	if "remediation action is done" in prompt:
		return {"closure_evidence_review": "Insufficient", "closure_recommendation": "Reject", "recommendation_reason": "No screenshot of the fix.",
			"confidence": 90, "summary": "Evidence missing.", "rationale": "r"}
	if "Propose a remediation plan" in prompt:
		return {"items": [{"title": "Enforce maker-checker on POs", "description": "Configure workflow", "priority": "High", "due_in_days": 21},
			{"title": "Review user roles", "description": "Quarterly", "priority": "Medium", "due_in_days": 45}, "Train buyers"],
			"root_cause_category": "Process", "theme": "segregation of duties", "confidence": 80, "summary": "Three actions.", "rationale": "r"}
	if "policy is due for review" in prompt:
		return {"change_summary": "Align section 4 with NCA ECC-2:2024.", "advice_html": "<p>Update 4.2</p>", "confidence": 70, "summary": "Update needed.", "rationale": "r"}
	if "weekly GRC briefing" in prompt:
		return {"advice_html": "<p>Overdue actions rose.</p>", "confidence": 75, "summary": "Week summary.", "rationale": "r"}
	if "automated control check failed" in prompt:
		return {"advice_html": "<p>Re-enable MFA.</p>", "confidence": 80, "summary": "MFA disabled for admins.", "rationale": "r"}
	if "Advise the approver on this exception" in prompt:
		return {"advice_html": "<p>Approve for 3 months only.</p>", "confidence": 70, "summary": "Shorten.", "rationale": "r"}
	if "Profile this new third party" in prompt:
		return {"criticality": "High", "data_access": "Personal Data", "system_access": "Hosted Service", "hosting_location": "Outside Kingdom",
			"confidence": 85, "summary": "Critical processor.", "rationale": "r", "advice_html": "<p>Needs a DPA.</p>"}
	return {"confidence": 50, "summary": "n/a"}


class _Mock(BaseHTTPRequestHandler):
	def log_message(self, *a):
		pass

	def do_POST(self):
		body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
		prompt = body["messages"][-1]["content"]
		SEEN.append(prompt)
		resp = json.dumps({"choices": [{"message": {"content": json.dumps(_reply(prompt), ensure_ascii=False)}}],
			"usage": {"prompt_tokens": 100, "completion_tokens": 30}}).encode()
		self.send_response(200)
		self.send_header("Content-Type", "application/json")
		self.end_headers()
		self.wfile.write(resp)


def _user(email, roles):
	if not frappe.db.exists("User", email):
		frappe.get_doc({"doctype": "User", "email": email, "first_name": email.split("@")[0], "send_welcome_email": 0}).insert(ignore_permissions=True)
	frappe.get_doc("User", email).add_roles(*roles)
	return email


def _reset(code, **kw):
	frappe.db.set_value("GRC AI Automation", code, {"paused": 0, "paused_reason": None, "enabled": 1, "runs": 0, "suggestions": 0, "accepted": 0,
		"partly_accepted": 0, "rejected": 0, "auto_applied": 0, "acceptance_rate": 0, **kw}, update_modified=False)


def _sugg(doctype, name, automation=None):
	f = {"reference_doctype": doctype, "reference_name": name}
	if automation:
		f["automation"] = automation
	return frappe.get_all("GRC AI Suggestion", filters=f, pluck="name", order_by="creation desc")


def run():
	RESULTS.clear()
	SEEN.clear()
	frappe.set_user("Administrator")
	frappe.flags.in_test = True
	from alphax_grc_suite.ai import automation as A
	from alphax_grc_suite.ai import automation_seed
	from alphax_grc_suite.internal_audit import seed

	mgr = _user("v213mgr@test.local", ["GRC Manager", "System Manager"])
	dpo = _user("v213dpo@test.local", ["Data Protection Officer"])
	s = frappe.get_single("GRC Settings")
	saved = {k: s.get(k) for k in ("ai_automation_enabled", "ai_automation_monthly_budget", "ai_automation_daily_cap", "agents_paused")}
	srv = HTTPServer(("127.0.0.1", PORT), _Mock)
	threading.Thread(target=srv.serve_forever, daemon=True).start()
	prov = "[V213] mock"
	others = frappe.get_all("GRC AI Provider", filters={"is_default": 1, "name": ["!=", prov]}, pluck="name")
	try:
		frappe.db.set_single_value("GRC Settings", {"ai_automation_enabled": 1, "ai_automation_monthly_budget": 0, "ai_automation_daily_cap": 500, "agents_paused": 0})
		if not frappe.db.exists("GRC AI Provider", prov):
			frappe.get_doc({"doctype": "GRC AI Provider", "provider_name": prov, "provider_type": "OpenAI-Compatible", "base_url": f"http://127.0.0.1:{PORT}/v1",
				"model": "mock", "api_key": "x", "max_classification": "Confidential", "is_default": 1, "cost_per_m_input": 3, "cost_per_m_output": 15}).insert()
		for o in others:
			frappe.db.set_value("GRC AI Provider", o, "is_default", 0)
		frappe.db.set_value("GRC AI Provider", prov, {"is_default": 1, "enabled": 1, "max_classification": "Confidential", "base_url": f"http://127.0.0.1:{PORT}/v1"})
		seed._skills()
		automation_seed.seed()
		for dt, fld in (("GRC Third Party", "party_name"), ("GRC Incident", "title"), ("GRC Risk", "title"), ("GRC Finding", "title"), ("GRC Exception", "title")):
			for n in frappe.get_all(dt, filters={fld: ["like", "[V213]%"]}, pluck="name"):
				if dt == "GRC Finding":
					for a in frappe.get_all("GRC Action", filters={"reference_doctype": dt, "reference_name": n}, pluck="name"):
						frappe.delete_doc("GRC Action", a, force=True, ignore_permissions=True)
				d = frappe.get_doc(dt, n)
				if d.docstatus == 1:
					d.cancel()
				frappe.delete_doc(dt, n, force=True, ignore_permissions=True)
		for n in frappe.get_all("GRC Action", filters={"title": ["like", "[V213]%"]}, pluck="name"):
			frappe.delete_doc("GRC Action", n, force=True, ignore_permissions=True)
		frappe.db.delete("GRC AI Suggestion", {"automation": ["in", [a["automation_code"] for a in automation_seed.AUTOMATIONS]]})
		for a in automation_seed.AUTOMATIONS:
			_reset(a["automation_code"])
		A.clear_cache()
		frappe.db.commit()
		ok("12 automation skills seeded", frappe.db.count("GRC AI Skill", {"name": ["like", "auto_%"]}) == 12)
		ok("12 automations seeded", all(frappe.db.exists("GRC AI Automation", a["automation_code"]) for a in automation_seed.AUTOMATIONS))
		boot = frappe._dict()
		A.boot_session(boot)
		ok("boot lists watched record types", "GRC Incident" in boot.grc_ai_auto_doctypes and "GRC Risk" in boot.grc_ai_auto_doctypes)

		# 1. guardrails on configuration
		bad = frappe.get_doc({"doctype": "GRC AI Automation", "automation_code": "v213-bad", "title": "bad", "trigger": "On Create",
			"reference_doctype": "GRC Risk", "skill": "auto_risk_enrich", "mappings": [{"output_key": "status", "target_field": "status"}]})
		raises("status can never be mapped", lambda: bad.insert())
		bad.mappings[0].target_field, bad.mappings[0].output_key = "risk_owner", "risk_owner"
		bad.condition = "doc.status =="
		raises("broken condition refused", lambda: bad.insert())

		# 2. incident triage: suggestion, value checking, urgent notice, HTML cleaned
		inc = frappe.get_doc({"doctype": "GRC Incident", "title": "[V213] Customer IDs emailed to wrong recipient", "incident_type": "Other",
			"severity": "Low", "detected_on": nowdate(), "incident_lead": mgr, "description": "Spreadsheet with national IDs sent to an outside address."}).insert()
		names = _sugg("GRC Incident", inc.name, "incident-triage")
		sg = frappe.get_doc("GRC AI Suggestion", names[0]) if names else None
		ok("incident triage ran on create", bool(sg) and sg.status == "Pending" and sg.confidence == 88)
		fields = {r.fieldname: r.suggested_value for r in sg.fields} if sg else {}
		ok("valid values kept", fields.get("incident_type") == "Personal Data Breach" and fields.get("personal_data_involved") == "1"
			and fields.get("regulator_notify_required") == "1", str(fields))
		ok("invalid option dropped (Catastrophic is not a severity)", "severity" not in fields)
		ok("record not changed in Suggest only mode", frappe.db.get_value("GRC Incident", inc.name, "incident_type") == "Other")
		ok("advice HTML sanitised", sg and "<script>" not in (sg.advice or "") and "Isolate" in (sg.advice or ""))
		ok("urgent suggestion notifies lead and DPO", sg and sg.urgent and frappe.db.exists("Notification Log", {"document_name": sg.name, "for_user": mgr})
			and frappe.db.exists("Notification Log", {"document_name": sg.name, "for_user": dpo}))
		ok("AI call costed and linked", sg and frappe.db.get_value("GRC AI Invocation", sg.invocation, "cost_estimate") > 0)
		ok("pending suggestion shown on the form", A.pending_for("GRC Incident", inc.name)[0]["name"] == sg.name)
		inc.reload()
		inc.description += " More detail."
		inc.save()
		ok("on-create automation does not re-run on edit", len(_sugg("GRC Incident", inc.name)) == 1)
		raises("rejecting needs a reason", lambda: A.decide(sg.name, accept=[]))
		r = A.decide(sg.name, accept=["incident_type", "personal_data_involved"])
		inc.reload()
		ok("accepted fields applied", inc.incident_type == "Personal Data Breach" and inc.personal_data_involved == 1)
		ok("partial acceptance recorded", r["status"] == "Partly Accepted")
		ok("AI invocation review recorded", frappe.db.get_value("GRC AI Invocation", sg.invocation, "review_status") == "Edited and Accepted")
		raises("a decided suggestion cannot be decided again", lambda: A.decide(sg.name, accept=["severity"]))

		# 3. risk: auto-fill empty fields when confident; undo
		lik = frappe.get_all("GRC Likelihood Level", pluck="name", limit=1)[0]
		imp = frappe.get_all("GRC Impact Level", pluck="name", limit=1)[0]
		rk = frappe.get_doc({"doctype": "GRC Risk", "title": "[V213] Supplier leaks customer data", "risk_owner": mgr,
			"inherent_likelihood": lik, "inherent_impact": imp, "cause": "Already written by the owner"}).insert()
		rk.reload()
		ok("empty fields filled automatically", rk.event == "Supplier data leak" and rk.consequence == "Regulatory fine" and rk.title_ar == "تسرب بيانات المورد")
		ok("a field the person wrote is never overwritten", rk.cause == "Already written by the owner")
		ok("unknown link value ignored", rk.inherent_likelihood == lik)
		rs = frappe.get_doc("GRC AI Suggestion", _sugg("GRC Risk", rk.name, "risk-enrich")[0])
		ok("auto-filled fields marked applied", {r.fieldname for r in rs.fields if r.applied} >= {"event", "consequence", "title_ar"}
			and not any(r.applied for r in rs.fields if r.fieldname == "cause"))
		ok("risk comment records the AI change", frappe.db.exists("Comment", {"reference_doctype": "GRC Risk", "reference_name": rk.name, "content": ["like", "%risk-enrich%"]}))
		A.undo(rs.name, "Wrong treatment")
		rk.reload()
		ok("undo restores the earlier values", not rk.event and not rk.title_ar and rk.cause == "Already written by the owner")
		ok("undo counts as a rejection", frappe.db.get_value("GRC AI Automation", "risk-enrich", "rejected") == 1)

		# 4. learning: the next prompt carries reviewers' decisions
		ctx = A.build_context(frappe.get_doc("GRC AI Automation", "risk-enrich"), rk)
		fb = ctx.get("feedback_from_reviewers") or {}
		ok("reviewers' rejection reasons fed back", any(x["reviewer_reason"] == "Wrong treatment" for x in fb.get("rejected", [])))
		ok("risk context offers valid levels and duplicates", ctx.get("likelihood_levels") and "possible_duplicates" in ctx)

		# 5. action closure: On Change with watch field and condition, default value treated as empty
		act = frappe.get_doc({"doctype": "GRC Action", "title": "[V213] Fix PO approvals", "action_owner": mgr, "due_date": add_days(nowdate(), 10),
			"status": "Open"}).insert()
		act.description = "edited"
		act.save()
		ok("no run while the condition is false", not _sugg("GRC Action", act.name))
		act.reload()
		act.status, act.completion_notes = "Pending Verification", "Done, see ticket"
		act.save()
		act.reload()
		ok("closure check ran when status changed", bool(_sugg("GRC Action", act.name, "action-closure-check")))
		ok("advisory closure fields filled (default counted as empty)", act.closure_evidence_review == "Insufficient" and act.closure_recommendation == "Reject")
		ok("applying AI changes does not trigger automations again", len(_sugg("GRC Action", act.name)) == 1)

		# 6. finding: proposed actions become real actions on acceptance
		fd = frappe.get_doc({"doctype": "GRC Finding", "title": "[V213] Buyers approve their own POs", "severity": "High", "status": "Open",
			"finding_owner": mgr, "condition": "c"}).insert()
		fs = _sugg("GRC Finding", fd.name, "finding-action-plan")
		v = A.suggestion_view(fs[0]) if fs else {}
		ok("remediation plan proposed for a confirmed finding", len(v.get("items", [])) == 3)
		r = A.decide(fs[0], accept=["theme"], items=[0, 2])
		made = frappe.get_all("GRC Action", filters={"reference_doctype": "GRC Finding", "reference_name": fd.name}, fields=["title", "priority", "due_date", "action_owner"])
		ok("accepted items created as actions", len(made) == 2 and r["created"] and {m.title for m in made} == {"Enforce maker-checker on POs", "Train buyers"})
		ok("action takes item priority and due days", any(m.priority == "High" and str(m.due_date) == add_days(nowdate(), 21) for m in made))
		ok("plain-text item gets the finding's severity", any(m.title == "Train buyers" and m.priority == "High" for m in made))
		ok("action owned by the finding owner", all(m.action_owner == mgr for m in made))
		fd2 = frappe.get_doc({"doctype": "GRC Finding", "title": "[V213] Draft only", "severity": "Low", "is_draft_observation": 1, "status": "Open"}).insert()
		ok("draft observations get no plan", not _sugg("GRC Finding", fd2.name))

		# 7. third party, exception (advice only), check failure dedupe
		tp = frappe.get_doc({"doctype": "GRC Third Party", "party_name": "[V213] Cloud Payroll LLC", "criticality": "Low", "data_access": "None",
			"services": "Hosts payroll and employee IDs"}).insert()
		ok("third-party profile suggested", any(r.fieldname == "data_access" and r.suggested_value == "Personal Data"
			for r in frappe.get_doc("GRC AI Suggestion", _sugg("GRC Third Party", tp.name)[0]).fields))
		chk = frappe.get_all("GRC Check", pluck="name", limit=1)
		if chk:
			for _ in range(2):
				frappe.get_doc({"doctype": "GRC Check Run", "check": chk[0], "status": "Fail", "violations": 3, "run_on": nowdate(), "message": "3 admins without MFA"}).insert(ignore_permissions=True)
			ok("repeat failures of one check share a cooldown", frappe.db.count("GRC AI Suggestion", {"automation": "check-failure-remediation", "dedupe_key": f"check={chk[0]}"}) == 1)
			cs = frappe.get_doc("GRC AI Suggestion", {"automation": "check-failure-remediation", "dedupe_key": f"check={chk[0]}"})
			ok("advice-only suggestion has no field changes", not cs.fields and "MFA" in cs.advice)
		ex = frappe.get_doc({"doctype": "GRC Exception", "title": "[V213] Legacy app without SSO", "exception_type": "Business Requirement",
			"valid_until": add_days(nowdate(), 90), "justification": "Vendor support ends next year", "control": frappe.get_all("GRC Control", pluck="name", limit=1)[0]})
		ex.insert()
		ok("exception request gets advice", bool(_sugg("GRC Exception", ex.name, "exception-review")))

		# 8. scheduled: policy review prep and weekly digest
		pc = "V213-POL"
		for n in frappe.get_all("GRC Policy", filters={"policy_code": pc}, pluck="name"):
			frappe.delete_doc("GRC Policy", n, force=True, ignore_permissions=True)
		pol = frappe.get_doc({"doctype": "GRC Policy", "policy_code": pc, "title": "[V213] Access policy", "policy_owner": mgr, "version": "1",
			"content": "<p>Passwords rotate every 90 days.</p>"}).insert()
		frappe.db.set_value("GRC Policy", pol.name, {"status": "Published", "next_review_date": add_days(nowdate(), -3650)})  # most overdue goes first
		A.daily()
		ok("daily run prepares the policy review", bool(_sugg("GRC Policy", pol.name, "policy-review-prep")))
		A.daily()
		ok("cooldown stops a second daily run", len(_sugg("GRC Policy", pol.name, "policy-review-prep")) == 1)
		A.weekly()
		dg = frappe.get_all("GRC AI Suggestion", filters={"automation": "weekly-briefing"}, pluck="name")
		ok("weekly briefing written", len(dg) == 1 and "Overdue" in frappe.db.get_value("GRC AI Suggestion", dg[0], "advice"))
		ok("briefing delivered to GRC managers", frappe.db.exists("Notification Log", {"document_name": dg[0], "for_user": mgr}))
		ok("digest prompt carried live metrics", any("risks_above_appetite" in p for p in SEEN))

		# 9. global guardrails
		frappe.db.set_single_value("GRC Settings", "ai_automation_enabled", 0)
		i2 = frappe.get_doc({"doctype": "GRC Incident", "title": "[V213] switched off", "incident_type": "Other", "severity": "Low", "detected_on": nowdate()}).insert()
		ok("global switch stops automations", not _sugg("GRC Incident", i2.name))
		frappe.db.set_single_value("GRC Settings", {"ai_automation_enabled": 1, "agents_paused": 1})
		i3 = frappe.get_doc({"doctype": "GRC Incident", "title": "[V213] paused", "incident_type": "Other", "severity": "Low", "detected_on": nowdate()}).insert()
		ok("agents' global pause stops automations", not _sugg("GRC Incident", i3.name))
		frappe.db.set_single_value("GRC Settings", {"agents_paused": 0, "ai_automation_monthly_budget": 0.0000001})
		i4 = frappe.get_doc({"doctype": "GRC Incident", "title": "[V213] budget", "incident_type": "Other", "severity": "Low", "detected_on": nowdate()}).insert()
		ok("monthly budget stops automations", not _sugg("GRC Incident", i4.name))
		frappe.db.set_single_value("GRC Settings", "ai_automation_monthly_budget", 0)
		frappe.db.set_value("GRC AI Automation", "incident-triage", "max_runs_per_day", 1)
		A.clear_cache()
		i5 = frappe.get_doc({"doctype": "GRC Incident", "title": "[V213] cap", "incident_type": "Other", "severity": "Low", "detected_on": nowdate()}).insert()
		ok("per-automation daily cap honoured", not _sugg("GRC Incident", i5.name))
		frappe.db.set_value("GRC AI Automation", "incident-triage", "max_runs_per_day", 50)
		frappe.clear_document_cache("GRC AI Automation", "incident-triage")

		# 10. auto-pause after repeated rejection, resume
		_reset("incident-triage", auto_pause_after=2, auto_pause_below=40)
		frappe.clear_document_cache("GRC AI Automation", "incident-triage")
		A.clear_cache()
		for t in ("[V213] reject 1", "[V213] reject 2"):
			ix = frappe.get_doc({"doctype": "GRC Incident", "title": t, "incident_type": "Other", "severity": "Low", "detected_on": nowdate()}).insert()
			A.decide(_sugg("GRC Incident", ix.name)[0], accept=[], reason="Not a breach")
		a = frappe.get_doc("GRC AI Automation", "incident-triage")
		ok("automation pauses itself when reviewers keep rejecting", a.paused == 1 and "0.0%" in (a.paused_reason or "") or a.paused == 1)
		ok("managers told about the pause", frappe.db.exists("Notification Log", {"document_type": "GRC AI Automation", "document_name": "incident-triage", "for_user": mgr}))
		i6 = frappe.get_doc({"doctype": "GRC Incident", "title": "[V213] after pause", "incident_type": "Other", "severity": "Low", "detected_on": nowdate()}).insert()
		ok("paused automation does not run", not _sugg("GRC Incident", i6.name))
		A.resume("incident-triage")
		ok("resume clears the pause and the counters", frappe.db.get_value("GRC AI Automation", "incident-triage", "paused") == 0
			and frappe.db.get_value("GRC AI Automation", "incident-triage", "rejected") == 0)
		r = A.run("incident-triage", "GRC Incident", i6.name, force=True)
		ok("run now works on demand", bool(r))

		# 11. permissions and centre
		viewer = _user("v213view@test.local", [])
		frappe.set_user(viewer)
		ok("no read access, no suggestions shown", A.pending_for("GRC Incident", inc.name) == [])
		raises("no write access, no decision", lambda: A.decide(r, accept=["incident_type"]))
		frappe.set_user("Administrator")
		c = A.centre()
		ok("centre summarises automations", len(c["automations"]) >= 12 and c["suggestions"] >= 10 and c["hours_saved"] > 0 and "trend" in c)
		ok("centre page installed", frappe.db.exists("Page", "grc-ai-automation-centre"))
		ok("centre on the GRC workspace", "grc-ai-automation-centre" in frappe.as_json(frappe.get_doc("Workspace", "GRC").as_dict()))
	finally:
		frappe.set_user("Administrator")
		srv.shutdown()
		frappe.db.set_single_value("GRC Settings", {k: (v if v is not None else {"ai_automation_enabled": 1, "ai_automation_daily_cap": 500}.get(k, 0)) for k, v in saved.items()})
		for o in others:
			frappe.db.set_value("GRC AI Provider", o, "is_default", 1)
		if others:
			frappe.db.set_value("GRC AI Provider", prov, "is_default", 0)
		for a in automation_seed.AUTOMATIONS:
			_reset(a["automation_code"], max_runs_per_day=a.get("max_runs_per_day", 50), auto_pause_after=10, auto_pause_below=40)
		A.clear_cache()
		frappe.flags.in_test = False
		frappe.db.commit()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] for r in RESULTS if not r[0]]}
