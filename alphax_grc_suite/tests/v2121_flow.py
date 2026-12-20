# Copyright (c) 2026, Neotec Integrated Solutions
"""2.12.1: draft observations raised automatically from testing, AI enrichment, confirm/redraft, internal audit dashboard.
Run: bench --site <site> execute alphax_grc_suite.tests.v2121_flow.run"""

import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import frappe
from frappe.utils import add_days, nowdate

from alphax_grc_suite.tests.ia_flow import RESULTS, ok, raises

PORT = 18767


class _Mock(BaseHTTPRequestHandler):
	def log_message(self, *a):
		pass

	def do_POST(self):
		body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
		prompt = body["messages"][-1]["content"]
		if "Brief the Chief Audit Executive" in prompt:
			out = {"headline": "Plan on track", "summary_html": "<p>ok</p>", "attention": [{"item": "x", "why": "y", "record": "z"}], "actions_this_week": ["a"]}
		else:
			out = {"title": "Requisitioners approve their own POs", "condition": "AI condition", "criteria": "AI criteria", "cause": "AI cause",
				"effect": "AI effect", "recommendation": "AI recommendation", "severity": "Critical", "root_cause_category": "Process", "theme": "segregation of duties"}
		resp = json.dumps({"choices": [{"message": {"content": json.dumps(out)}}], "usage": {"prompt_tokens": 50, "completion_tokens": 20}}).encode()
		self.send_response(200)
		self.send_header("Content-Type", "application/json")
		self.end_headers()
		self.wfile.write(resp)


def _cleanup():
	for f in frappe.get_all("GRC Finding", filters={"title": ["like", "%[V2121]%"]}, pluck="name"):
		frappe.delete_doc("GRC Finding", f, force=True, ignore_permissions=True)
	for dt in ("GRC Audit Analytic", "GRC Audit Procedure"):
		for n in frappe.get_all(dt, filters={"title": ["like", "[V2121]%"]}, pluck="name"):
			for f in frappe.get_all("GRC Finding", filters={"source_name": n}, pluck="name"):
				frappe.delete_doc("GRC Finding", f, force=True, ignore_permissions=True)
			frappe.delete_doc(dt, n, force=True, ignore_permissions=True)


def run():
	RESULTS.clear()
	frappe.set_user("Administrator")
	frappe.flags.in_test = True
	_cleanup()
	s = frappe.get_single("GRC Settings")
	saved = {k: s.get(k) for k in ("ia_auto_draft", "ia_auto_draft_ai", "ia_auto_draft_min")}
	srv = None
	try:
		frappe.db.set_single_value("GRC Settings", {"ia_auto_draft": 1, "ia_auto_draft_ai": 0, "ia_auto_draft_min": 2})
		from alphax_grc_suite.internal_audit import analytics
		from alphax_grc_suite.internal_audit import auto_observe as AO

		ctrl = frappe.get_all("GRC Control", pluck="name", limit=1, order_by="name")[0]
		eng = frappe.get_doc({"doctype": "GRC Audit Engagement", "title": "[V2121] Payments audit", "status": "Fieldwork",
			"start_date": add_days(nowdate(), -20), "end_date": add_days(nowdate(), -1)}).insert()

		# 1. procedure tested with exceptions -> draft
		p = frappe.get_doc({"doctype": "GRC Audit Procedure", "engagement": eng.name, "title": "[V2121] PO approval test",
			"procedure_type": "Test of Operating Effectiveness", "control": ctrl, "sample_size": 40}).insert()
		ok("no draft before testing", not frappe.db.get_value("GRC Finding", {"source_name": p.name}))
		p.result, p.exceptions, p.result_note = "Effective with Exceptions", 3, "3 POs approved by the requester"
		p.save()
		fname = frappe.db.get_value("GRC Audit Procedure", p.name, "finding")
		f = frappe.get_doc("GRC Finding", fname) if fname else None
		ok("draft raised when testing finds exceptions", bool(f) and f.is_draft_observation == 1 and f.draft_origin == "Automatic")
		ok("draft carries the test data", f and "3 exception(s) in a sample of 40" in (f.condition or "") and "requester" in f.condition)
		ok("draft is linked to engagement, procedure and control", f and f.engagement == eng.name and f.procedure == p.name and f.control == ctrl)
		ok("severity follows the result", f and f.severity == "Medium")
		ok("criteria filled from the control", f and ctrl in (f.criteria or ""))
		p.reload()
		p.result = "Ineffective"
		p.save()
		ok("only one draft per procedure", frappe.db.count("GRC Finding", {"source_doctype": "GRC Audit Procedure", "source_name": p.name}) == 1)

		from alphax_grc_suite.internal_audit.reporting import engagement_findings

		ok("drafts stay out of the report", fname not in engagement_findings(eng.name))

		# 2. design review inadequate -> draft
		p2 = frappe.get_doc({"doctype": "GRC Audit Procedure", "engagement": eng.name, "title": "[V2121] Vendor master design",
			"procedure_type": "Design Review", "control": ctrl}).insert()
		p2.design_conclusion = "Inadequate"
		p2.save()
		f2 = frappe.db.get_value("GRC Finding", {"source_name": p2.name}, ["name", "severity"], as_dict=True)
		ok("draft raised when design is inadequate", bool(f2) and f2.severity == "High")

		# 3. effective result -> no draft
		p3 = frappe.get_doc({"doctype": "GRC Audit Procedure", "engagement": eng.name, "title": "[V2121] Clean test",
			"procedure_type": "Test of Operating Effectiveness"}).insert()
		p3.result = "Effective"
		p3.save()
		ok("no draft when the control is effective", not frappe.db.get_value("GRC Finding", {"source_name": p3.name}))

		# 4. analytic in an engagement with exceptions -> draft, honouring the minimum
		an = frappe.get_doc({"doctype": "GRC Audit Analytic", "title": "[V2121] draft controls", "engagement": eng.name, "procedure": p3.name,
			"source_doctype": "GRC Control", "test_type": "Exception Filter", "exception_filters": json.dumps({"status": "Draft"}),
			"date_field": "", "amount_field": ""}).insert()
		frappe.db.set_single_value("GRC Settings", "ia_auto_draft_min", 100000)
		r = analytics.run_analytic(an.name)
		ok("no draft below the minimum exceptions", not r.get("draft_observation"))
		frappe.db.set_single_value("GRC Settings", "ia_auto_draft_min", 1)
		r = analytics.run_analytic(an.name)
		fa = r.get("draft_observation")
		ok("analytic with exceptions raises a draft", bool(fa) and r["exceptions"] >= 1, str(r))
		ok("analytic draft names examples", fa and "Examples:" in (frappe.db.get_value("GRC Finding", fa, "condition") or ""))
		ok("analytic draft linked back to its procedure", frappe.db.get_value("GRC Audit Procedure", p3.name, "finding") == fa)
		r2 = analytics.run_analytic(an.name)
		ok("re-run does not duplicate the draft", r2.get("draft_observation") == fa and frappe.db.count("GRC Finding", {"source_name": an.name}) == 1)
		an2 = frappe.get_doc({"doctype": "GRC Audit Analytic", "title": "[V2121] no engagement", "source_doctype": "GRC Control",
			"test_type": "Exception Filter", "exception_filters": json.dumps({"status": "Draft"}), "date_field": "", "amount_field": ""}).insert()
		ok("analytic outside an engagement raises no draft (alerts handle it)", not analytics.run_analytic(an2.name).get("draft_observation"))

		# 5. switch off
		frappe.db.set_single_value("GRC Settings", "ia_auto_draft", 0)
		p4 = frappe.get_doc({"doctype": "GRC Audit Procedure", "engagement": eng.name, "title": "[V2121] Off test",
			"procedure_type": "Test of Operating Effectiveness"}).insert()
		p4.result, p4.exceptions = "Ineffective", 5
		p4.save()
		ok("setting off: no draft", not frappe.db.get_value("GRC Finding", {"source_name": p4.name}))
		frappe.db.set_single_value("GRC Settings", {"ia_auto_draft": 1, "ia_auto_draft_ai": 1})

		# 6. AI enrichment against a mock provider
		srv = HTTPServer(("127.0.0.1", PORT), _Mock)
		threading.Thread(target=srv.serve_forever, daemon=True).start()
		prov = "[V2121] mock"
		if not frappe.db.exists("GRC AI Provider", prov):
			frappe.get_doc({"doctype": "GRC AI Provider", "provider_name": prov, "provider_type": "OpenAI-Compatible",
				"base_url": f"http://127.0.0.1:{PORT}/v1", "model": "mock", "api_key": "x", "max_classification": "Confidential", "is_default": 1}).insert()
		others = frappe.get_all("GRC AI Provider", filters={"is_default": 1, "name": ["!=", prov]}, pluck="name")
		for o in others:
			frappe.db.set_value("GRC AI Provider", o, "is_default", 0)
		frappe.db.set_value("GRC AI Provider", prov, {"is_default": 1, "enabled": 1, "max_classification": "Confidential", "base_url": f"http://127.0.0.1:{PORT}/v1"})
		from alphax_grc_suite.internal_audit import seed

		seed._skills()
		ok("dashboard briefing skill seeded", frappe.db.exists("GRC AI Skill", "ia_dashboard_brief"))
		frappe.db.commit()
		p5 = frappe.get_doc({"doctype": "GRC Audit Procedure", "engagement": eng.name, "title": "[V2121] AI test",
			"procedure_type": "Test of Operating Effectiveness", "control": ctrl}).insert()
		p5.result, p5.exceptions = "Ineffective", 6
		p5.save()
		f5 = frappe.get_doc("GRC Finding", frappe.db.get_value("GRC Audit Procedure", p5.name, "finding"))
		ok("AI wrote the draft", f5.condition == "AI condition" and f5.effect == "AI effect" and f5.draft_origin == "Automatic with AI", f5.condition)
		ok("AI severity and theme applied", f5.severity == "Critical" and f5.theme == "segregation of duties" and f5.root_cause_category == "Process")
		ok("AI call logged against the finding", frappe.db.exists("GRC AI Invocation", {"reference_doctype": "GRC Finding", "reference_name": f5.name, "skill": "finding_draft"}))
		f5.cause = "Auditor's own cause"
		f5.save()
		AO.apply_ai(f5.name, {"cause": "AI overwrite"})
		ok("AI never overwrites an edited draft", frappe.db.get_value("GRC Finding", f5.name, "cause") == "Auditor's own cause")
		AO.redraft(f5.name)
		ok("redraft on request replaces the fields", frappe.db.get_value("GRC Finding", f5.name, "cause") == "AI cause")

		# 7. confirm
		blank = frappe.get_doc("GRC Finding", fname)
		blank.effect = ""
		blank.save()
		raises("cannot confirm an incomplete draft", lambda: AO.confirm(blank.name))
		AO.confirm(f5.name)
		ok("confirmed draft becomes a reportable finding", frappe.db.get_value("GRC Finding", f5.name, "is_draft_observation") == 0
			and f5.name in engagement_findings(eng.name))
		raises("only drafts can be redrafted", lambda: AO.redraft(f5.name))

		# 8. dashboard
		from alphax_grc_suite.internal_audit import dashboard

		d = dashboard.get()
		ok("dashboard returns every section", all(k in d for k in ("plan", "active", "universe", "findings", "followup", "trend", "monitoring", "quality")))
		ok("dashboard counts drafts waiting", d["findings"]["draft_count"] >= 2)
		ok("dashboard flags the late engagement", any(e["name"] == eng.name and e["late"] for e in d["active"]) and d["plan"]["late"] >= 1)
		ok("trend covers 12 months", len(d["trend"]["labels"]) == 12 and len(d["trend"]["raised"]) == 12)
		ok("severity buckets present", set(d["findings"]["by_severity"]) == {"Critical", "High", "Medium", "Low", "Observation"})
		b = dashboard.brief()
		ok("AI briefing returns a draft", b["data"]["headline"] == "Plan on track")
		ok("dashboard page installed", frappe.db.exists("Page", "grc-ia-dashboard"))
		ok("dashboard on the internal audit sidebar", "grc-ia-dashboard" in frappe.as_json(frappe.get_doc("Workspace", "GRC").as_dict()))
		viewer = "v2121viewer@test.local"
		if not frappe.db.exists("User", viewer):
			frappe.get_doc({"doctype": "User", "email": viewer, "first_name": "Viewer", "send_welcome_email": 0}).insert(ignore_permissions=True)
		frappe.set_user(viewer)
		raises("dashboard needs read access", lambda: dashboard.get())
		frappe.set_user("Administrator")
		for o in others:
			frappe.db.set_value("GRC AI Provider", o, "is_default", 1)
		frappe.db.set_value("GRC AI Provider", prov, "is_default", 0)
	finally:
		frappe.set_user("Administrator")
		if srv:
			srv.shutdown()
		frappe.db.set_single_value("GRC Settings", saved)
		frappe.flags.in_test = False
		frappe.db.commit()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] for r in RESULTS if not r[0]]}
