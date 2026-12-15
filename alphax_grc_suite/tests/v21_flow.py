"""2.1 checks: regulatory change, BCP invocation, incident routing and portal, audit budget, analytics, KRI forecast, ESG, frameworks.
Run: bench --site <test-site> execute alphax_grc_suite.tests.v21_flow.run"""

import json

import frappe
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

from alphax_grc_suite.tests.ia_flow import RESULTS, _user, ok, raises


def run():
	RESULTS.clear()
	frappe.set_user("Administrator")
	cae = _user("cae@iatest.local", ["Chief Audit Executive", "GRC Manager"])
	a1 = _user("aud1@iatest.local", ["Internal Auditor"])
	a2 = _user("aud2@iatest.local", ["Internal Auditor", "Control Owner"])

	# frameworks
	for code in ("COSO-IC-2013", "ISO-31000-2018", "ISO-37301-2021", "PCI-DSS-4.0", "EU-DORA", "SOX-ITGC", "UAE-IAS"):
		ok(f"framework {code} seeded", frappe.db.count("GRC Requirement", {"framework": code, "is_group": 0}) >= 12)

	# regulatory change
	ctl = frappe.get_all("GRC Control", pluck="name", limit=1)[0]
	rc = frappe.get_doc({"doctype": "GRC Regulatory Change", "title": "[V21] NCA ECC amendment", "regulator": "NCA", "effective_on": add_days(nowdate(), 60),
		"change_owner": a2, "impact_level": "High", "impacts": [{"impact_type": "Control", "control": ctl, "description": "Tighten MFA scope"}]}).insert()
	ok("regulatory change days to effective", rc.days_to_effective == 60)
	ok("actions created from impacts", rc.create_actions() == 1 and frappe.db.get_value("GRC Regulatory Change", rc.name, "status") == "Actions Planned")
	rc = frappe.get_doc("GRC Regulatory Change", rc.name)
	rc.status = "Implemented"
	raises("cannot mark implemented with open actions", lambda: rc.save())

	# BCP invocation
	plan = frappe.get_all("GRC Continuity Plan", pluck="name", limit=1)
	if not plan:
		plan = [frappe.get_doc({"doctype": "GRC Continuity Plan", "plan_name": "[V21] ERP recovery", "plan_type": "Disaster Recovery"}).insert().name]
	inv = frappe.get_doc({"doctype": "GRC Continuity Invocation", "plan": plan[0], "invoked_on": add_to_date(now_datetime(), hours=-5),
		"log": [{"entry": "Failover started"}]}).insert()
	inv.status = "Stood Down"
	raises("stand-down needs lessons learned", lambda: inv.save())
	inv = frappe.get_doc("GRC Continuity Invocation", inv.name)
	inv.update({"status": "Stood Down", "lessons_learned": "Runbook step 4 unclear"})
	inv.save()
	ok("achieved RTO computed", 4.9 < inv.achieved_rto_hours < 5.2, inv.achieved_rto_hours)

	# incident routing and validation
	frappe.set_user(a1)
	inc = frappe.get_doc({"doctype": "GRC Incident", "title": "[V21] Suspicious vendor payment", "incident_type": "Fraud", "severity": "High",
		"detected_on": now_datetime(), "description": "Payment to new bank account"})
	inc.insert(ignore_permissions=True)
	frappe.set_user("Administrator")
	ok("incident reporter recorded", inc.reported_by == a1)
	inc.update({"route_to_internal_audit": 1, "assigned_auditor": a2, "incident_lead": cae})
	inc.save()
	ok("incident assigned to auditor", frappe.db.exists("ToDo", {"reference_name": inc.name, "allocated_to": a2}))
	inc.update({"status": "Closed", "resolution_report": "Payment recalled; vendor master locked"})
	raises("routed incident cannot close before validation", lambda: inc.save())
	from alphax_grc_suite.internal_audit import incidents

	frappe.set_user(a1)
	raises("reporter cannot validate", lambda: incidents.validate_resolution(inc.name))
	frappe.set_user(a2)
	inc = frappe.get_doc("GRC Incident", inc.name)
	if not inc.resolution_report:
		frappe.db.set_value("GRC Incident", inc.name, "resolution_report", "Payment recalled; vendor master locked")
	ok("independent auditor validates resolution", incidents.validate_resolution(inc.name, "checked bank recall"))
	frappe.set_user("Administrator")
	ok("incident web form exists", frappe.db.exists("Web Form", "report-incident"))

	# budget
	eng = frappe.get_doc({"doctype": "GRC Audit Engagement", "title": "[V21] Budget test", "budget_amount": 1000,
		"team": [{"user": a1, "team_role": "Engagement Lead", "hours_actual": 10, "hourly_rate": 80}],
		"expenses": [{"category": "Travel", "description": "Jeddah site visit", "amount": 500}]}).insert()
	ok("labour cost computed, unapproved expense excluded", eng.labour_cost == 800 and eng.expense_total == 0 and not eng.over_budget)
	frappe.set_user(a1)
	eng = frappe.get_doc("GRC Audit Engagement", eng.name)
	eng.expenses[0].approved = 1
	raises("auditor cannot approve expenses", lambda: eng.save(ignore_permissions=True))
	frappe.set_user(cae)
	eng = frappe.get_doc("GRC Audit Engagement", eng.name)
	eng.expenses[0].approved = 1
	eng.save(ignore_permissions=True)
	frappe.set_user("Administrator")
	ok("over budget flagged and CAE alerted", eng.over_budget == 1 and eng.actual_cost == 1300
		and frappe.db.exists("Notification Log", {"document_name": eng.name, "for_user": cae}))

	# analytics
	from alphax_grc_suite.internal_audit import analytics

	for t, extra in (("Outlier Detection", {}), ("Summary Statistics", {}), ("Aging Analysis", {"date_field": "creation"})):
		an = frappe.get_doc({"doctype": "GRC Audit Analytic", "title": f"[V21] {t}", "source_doctype": "GRC Requirement", "test_type": t,
			"amount_field": "sequence", "date_field": extra.get("date_field", ""), "frequency": "Daily", "alert_threshold": 0}).insert()
		r = analytics.run_analytic(an.name)
		stats = frappe.db.get_value("GRC Audit Analytic", an.name, "stats_json")
		ok(f"analytic {t} ran with statistics", r["population"] > 0 and stats, str(r))
	analytics.run_scheduled("Daily")
	ok("scheduled analytic raised alert when exceptions found", frappe.db.exists("GRC Monitoring Alert", {"source": "Data Analytic"})
		or all(frappe.db.get_value("GRC Audit Analytic", n, "exception_count") == 0 for n in frappe.get_all("GRC Audit Analytic", {"frequency": "Daily"}, pluck="name")))

	# KRI forecast
	risk = frappe.get_all("GRC Risk", pluck="name", limit=1)
	k = frappe.get_doc({"doctype": "GRC KRI", "kri_name": "[V21] Failed logins", "risk": risk[0] if risk else None, "direction": "Higher is Worse",
		"amber_threshold": 50, "red_threshold": 80, "readings": [{"reading_date": add_days(nowdate(), -30 * (5 - i)), "value": 10 + 8 * i} for i in range(5)]})
	k.insert()
	from frappe.desk.query_report import run as run_report

	data = run_report("GRC KRI Forecast", filters={"periods_ahead": 3})
	row = next((r for r in data["result"] if r.get("kri") == k.name), None)
	ok("KRI forecast projects a breach", row and row["trend"] == "worsening" and row["projected_status"] in ("Amber", "Red"), str(row))
	for rpt in ("GRC Audit Resource Utilisation",):
		ok(f"report {rpt} runs", "result" in run_report(rpt, filters={}))

	# ESG
	m = frappe.get_doc({"doctype": "GRC ESG Metric", "metric_name": "[V21] Saudization rate", "pillar": "Social", "unit": "%", "target": 35,
		"direction": "Higher is Better", "readings": [{"period": "2025", "value": 30}, {"period": "2026", "value": 37}]})
	if frappe.db.exists("GRC ESG Metric", m.metric_name):
		frappe.delete_doc("GRC ESG Metric", m.metric_name)
	m.insert()
	ok("ESG metric on track from latest reading", m.status == "On Track" and m.latest_period == "2026")

	# AI skill seeded
	ok("regulatory change AI skill seeded", frappe.db.exists("GRC AI Skill", "regulatory_change_impact"))
	ok("meeting types available", "Board of Directors" in frappe.get_meta("GRC Audit Committee Meeting").get_field("meeting_type").options)
	frappe.db.commit()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"\n{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] + " " + str(r[2]) for r in RESULTS if not r[0]]}
