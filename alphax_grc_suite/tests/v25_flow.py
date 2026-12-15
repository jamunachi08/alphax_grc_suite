"""2.5 checks: GRC Maturity removed; restored features from the original apps (dashboards, report studio, consulting actions,
policy categories, scheduled alerts, real-time evidence rules, new reports).
Run: bench --site <test-site> execute alphax_grc_suite.tests.v25_flow.run"""

import os

import frappe
from frappe.utils import add_days, add_to_date, getdate, now_datetime, nowdate

from alphax_grc_suite.tests.ia_flow import RESULTS, _user, ok, raises


def _new(doc):
	d = frappe.get_doc(doc)
	d.flags.ignore_mandatory = True
	d.flags.ignore_permissions = True
	d.insert()
	return d


def run():
	RESULTS.clear()
	frappe.set_user("Administrator")
	mgr = _user("mgr25@iatest.local", ["GRC Manager"])

	# ── GRC Maturity removed
	ok("no GRC Maturity DocTypes", not frappe.db.count("DocType", {"name": ["like", "GRC Maturity%"]}))
	ok("no GRC Maturity module", not frappe.db.exists("Module Def", "GRC Maturity"))
	ok("no GRC Maturity tables", not [t for t in frappe.db.sql_list("show tables") if t.startswith("tabGRC Maturity")])
	ok("no GRC Maturity roles", not frappe.get_all("Role", filters={"name": ["like", "GRC Maturity%"]}))
	www = frappe.get_app_path("alphax_grc_suite", "www")
	ok("respondent portal pages removed", not any(os.path.exists(os.path.join(www, f)) for f in ("grc-assessment.html", "grc-register.html")))

	# ── Pages and reports present
	for p in ("grc-framework-dashboard", "grc-consultant-inbox", "grc-nca-templates", "grc-aramco-ccc", "grc-audit-calendar",
			"grc-project-gantt", "grc-report-studio", "grc-kpi-dashboard"):
		ok(f"page {p}", frappe.db.exists("Page", p))
	from frappe.desk.query_report import run as run_report

	for rpt in ("GRC Asset Summary", "GRC ITGC Progress", "GRC AI Usage", "GRC Continuous Monitoring"):
		res = run_report(rpt, filters={})
		ok(f"report {rpt} runs", "result" in res, str(res)[:200])

	# ── Policy categories
	ok("policy categories seeded", frappe.db.count("GRC Policy Category") >= 12)
	from alphax_grc_suite.consulting import client_actions as ca

	client = "V25-CLIENT"
	if not frappe.db.exists("GRC Client Profile", client):
		_new({"doctype": "GRC Client Profile", "client_code": client, "client_name": "V25 Riyadh Holding", "country": "Saudi Arabia",
			"sector": "Government", "lead_consultant": mgr})
	res = ca.adopt_policy_library(client=client, only_mandatory=1)
	ok("policy library adopted for client", len(res["created"]) + len(res["existing"]) >= 5 and not res["failed"], str(res)[:200])
	again = ca.adopt_policy_library(client=client, only_mandatory=1)
	ok("adoption is idempotent", not again["created"])
	pol = frappe.get_doc("GRC Policy", (res["created"] or res["existing"])[0])
	ok("adopted policy carries its category", bool(pol.policy_category), pol.policy_category)

	# ── Questionnaire run from a template
	tpl = frappe.get_all("GRC Assessment Template", pluck="name", limit=1)
	if tpl:
		run_name = ca.start_assessment_run(tpl[0], client=client)
		n_q = len(frappe.get_doc("GRC Assessment Template", tpl[0]).questions)
		ok("questionnaire run created with every question", len(frappe.get_doc("GRC Assessment Run", run_name).responses) == n_q and n_q > 0)
	else:
		ok("assessment templates seeded", False)

	from alphax_grc_suite.api import dashboards as dash

	# ── Framework dashboard
	fw = "NCA-ECC-2" if frappe.db.exists("GRC Framework", "NCA-ECC-2") else frappe.get_all("GRC Framework", pluck="name", limit=1)[0]
	d = dash.framework_dashboard(fw)
	ok("framework dashboard has domains and requirements", d["requirements"] > 0 and len(d["domains"]) > 0, f"{fw} {d['requirements']}")
	ok("framework dashboard totals add up", sum(d["totals"].values()) == d["requirements"])

	# ── Consultant cockpit
	eng = _new({"doctype": "GRC Engagement", "engagement_title": "[V25] NCA rollout", "engagement_type": "Standard NCA Engagement",
		"client": client, "lead_consultant": mgr, "engagement_status": "Active"})
	cc = dash.consultant_cockpit()
	row = next((r for r in cc["engagements"] if r.name == eng.name), None)
	ok("consultant cockpit lists the engagement with a health score", row is not None and 0 <= row.health <= 100)

	# ── NCA library
	lib = dash.nca_library(client=client)
	ok("NCA template library loaded", len(lib["templates"]) >= 50, len(lib["templates"]))
	pick = next((t for t in lib["templates"] if t.kind == "Policy" and not t.adopted), None)
	if pick:
		from alphax_grc_suite.consulting.nca_templates import bulk_adopt

		bulk_adopt("Policy", [pick.template_code], client=client)
		lib2 = dash.nca_library(client=client)
		ok("adopted NCA template shows as adopted", next(t for t in lib2["templates"] if t.template_code == pick.template_code).adopted == 1)

	# ── Aramco CCC: renewal alerts and incident escalation
	from alphax_grc_suite.consulting import alerts

	cert = _new({"doctype": "GRC Aramco Certificate", "client": client, "certificate_number": "V25-CCC-001", "status": "Active",
		"issue_date": add_days(nowdate(), -345), "expiry_date": add_days(nowdate(), 20)})
	alerts.aramco_certificate_renewals()
	cert.reload()
	ok("certificate days to expiry computed", cert.days_to_expiry == 20, cert.days_to_expiry)
	ok("certificate marked Expiring Soon", cert.status == "Expiring Soon", cert.status)
	ok("30-day alert recorded once", str(cert.last_30day_alert_sent) == nowdate())
	alerts.aramco_certificate_renewals()
	ok("renewal kickoff date set 180 days before expiry", str(frappe.db.get_value("GRC Aramco Certificate", cert.name, "renewal_kickoff_date"))
		== str(add_days(cert.expiry_date, -180)))
	inc = _new({"doctype": "GRC Aramco Incident Notification", "client": client, "incident_title": "[V25] Supplier breach",
		"notification_status": "Interim Updates Running", "reported_on": add_to_date(now_datetime(), hours=-30),
		"next_update_due_on": add_to_date(now_datetime(), hours=-2)})
	alerts.aramco_incident_escalation()
	ok("overdue Aramco update flagged once", bool(frappe.cache.get_value(
		f"axg-aramco-inc-{inc.name}-{frappe.utils.get_datetime(inc.next_update_due_on).strftime('%Y%m%d%H')}", expires=True)))
	ad = dash.aramco_dashboard(client=client)
	ok("Aramco dashboard counts expiring certificate and overdue update", ad["summary"]["expiring_90"] >= 1 and ad["summary"]["updates_overdue"] >= 1,
		str(ad["summary"]))

	# ── Other daily alerts run cleanly
	for fn in ("third_party_reviews", "expiring_exceptions"):
		try:
			getattr(alerts, fn)()
			ok(f"alert job {fn} runs", True)
		except Exception as e:
			ok(f"alert job {fn} runs", False, str(e))

	# ── Audit calendar and roll forward
	year = getdate().year
	plan = _new({"doctype": "GRC Audit Plan", "title": f"[V25] Plan {year}", "plan_year": year, "status": "Approved",
		"items": [{"auditable_area": "Procure to pay", "plan_year_item": year, "planned_start": f"{year}-03-01", "planned_end": f"{year}-03-31",
			"item_status": "Planned", "audit_type": "Assurance"},
			{"auditable_area": "Ad hoc fraud review", "plan_year_item": year, "planned_start": f"{year}-05-01", "item_status": "Planned",
			"is_ad_hoc": 1}]})
	cal = dash.audit_calendar(year)
	ok("audit calendar shows the planned audit", any(e["title"] == "Procure to pay" for e in cal["events"]))
	new_plan = frappe.get_doc("GRC Audit Plan", dash.roll_forward_plan(plan.name))
	ok("plan rolled forward without the ad hoc audit", new_plan.plan_year == year + 1 and len(new_plan.items) == 1
		and str(new_plan.items[0].planned_start) == f"{year + 1}-03-01" and new_plan.status == "Draft", f"{new_plan.plan_year} {len(new_plan.items)}")

	# ── Project Gantt
	pp = _new({"doctype": "GRC Project Plan", "plan_title": "[V25] ECC implementation", "client": client, "status": "Active",
		"start_date": nowdate(), "tasks": [{"wbs": "1.0", "task_title": "Kickoff", "duration_days": 2},
			{"wbs": "1.1", "task_title": "Gap assessment", "duration_days": 5}, {"wbs": "2.0", "task_title": "Sign-off", "duration_days": 0, "is_milestone": 1}]})
	g = dash.gantt(pp.name)
	ok("gantt returns scheduled tasks", len(g["tasks"]) == 3 and all(t["start"] for t in g["tasks"]), str(g["tasks"])[:200])

	# ── KPI dashboard
	k = dash.kpi_dashboard()
	ok("KPI dashboard lists KPIs", k["summary"]["kpis"] >= 1, k["summary"])

	# ── Report Studio
	from alphax_grc_suite.api import studio

	defs = studio.list_definitions()
	ok("report definitions seeded", len(defs) >= 10, len(defs))
	bad = []
	for dfn in defs:
		try:
			studio.run_definition(dfn.name)
		except Exception as e:
			bad.append(f"{dfn.name}: {e}")
	ok("every seeded report definition runs", not bad, "; ".join(bad)[:300])
	name = studio.create_definition("[V25] Controls by status", "GRC Control", group_by="status")
	out = studio.run_definition(name)
	ok("builder definition groups records", out["total"] >= 1 and len(out["labels"]) >= 1)
	raises("builder rejects unknown group field", lambda: studio.create_definition("[V25] bad", "GRC Risk", group_by="no_such_field"))
	raises("builder rejects non-GRC doctypes", lambda: studio.create_definition("[V25] users", "User"))

	# ── Real-time evidence rule on an ERPNext record
	if frappe.db.exists("DocType", "Supplier"):
		rule = _new({"doctype": "GRC Evidence Rule", "rule_name": "[V25] Supplier has a tax ID", "framework": "NCA ECC-2:2024",
			"control_reference": "4-1-2", "source_doctype": "Supplier", "evaluation_type": "Field Must Be Set", "field_to_check": "tax_id",
			"is_active": 1, "evaluate_on_save": 1})
		alerts.clear_rule_cache()
		ok("real-time rule doctypes cached", "Supplier" in alerts.realtime_doctypes())
		before = frappe.db.count("GRC Evidence Rule Evaluation", {"rule": rule.name})
		sup = frappe.get_all("Supplier", pluck="name", limit=1)
		if not sup:
			sg = frappe.get_all("Supplier Group", pluck="name", limit=1)
			sup = [_new({"doctype": "Supplier", "supplier_name": "V25 Supplier", "supplier_group": sg[0] if sg else None}).name]
		frappe.get_doc("Supplier", sup[0]).save()
		ok("saving a supplier evaluates the rule", frappe.db.count("GRC Evidence Rule Evaluation", {"rule": rule.name}) > before)

	frappe.db.rollback()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"\n{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] + " " + str(r[2]) for r in RESULTS if not r[0]]}
