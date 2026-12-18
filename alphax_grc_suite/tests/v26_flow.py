"""2.6 checks: quality scan, framework crosswalks and projection, assessment campaigns, requirement assignment,
threat intelligence (KEV, EPSS, ATT&CK), journeys, responsibility matrix, third-party contracts, ISO context.
Run: bench --site <test-site> execute alphax_grc_suite.tests.v26_flow.run"""

import json

import frappe
from frappe.utils import add_days, nowdate

from alphax_grc_suite.tests.ia_flow import RESULTS, _user, ok, raises

T = "[V26]"


def _new(doc, mandatory=False):
	d = frappe.get_doc(doc)
	d.flags.ignore_mandatory = not mandatory
	d.flags.ignore_permissions = True
	d.insert()
	return d


def _cleanup():
	for dt, field in (("GRC Requirement Mapping Set", "title"), ("GRC Assessment Campaign", "title"), ("GRC Journey", "title"),
			("GRC Responsibility Matrix", "title"), ("GRC Third Party Contract", "contract_title"), ("GRC Context Issue", "issue"),
			("GRC Interested Party", "party"), ("GRC Security Objective", "objective"), ("GRC Vulnerability", "title"),
			("GRC Risk", "title"), ("GRC Assessment", "title")):
		for n in frappe.get_all(dt, filters={field: ["like", f"{T}%"]}, pluck="name"):
			frappe.delete_doc(dt, n, force=True, ignore_permissions=True)
	for dt, n in (("GRC Control", "V26-CTL-1"), ("GRC Threat", f"{T} Credential abuse"), ("GRC Third Party", f"{T} Cloud Host"),
			("GRC Auditable Entity", f"{T} Treasury")):
		if frappe.db.exists(dt, n):
			frappe.delete_doc(dt, n, force=True, ignore_permissions=True)
	for cve in ("CVE-2099-0001", "CVE-2099-0002", "CVE-2099-0003"):
		frappe.db.delete("GRC Security Advisory", {"name": cve})
	frappe.db.commit()


def run():
	RESULTS.clear()
	frappe.set_user("Administrator")
	_cleanup()
	mgr = _user("mgr26@iatest.local", ["GRC Manager"])
	owner = _user("own26@iatest.local", ["Control Owner"])
	other = _user("ro26@iatest.local", ["Risk Owner"])
	frappe.db.commit()
	from frappe.desk.query_report import run as run_report

	for p in ("grc-quality-scan", "grc-my-requirements", "grc-attack-matrix"):
		ok(f"page {p}", frappe.db.exists("Page", p))

	# ── 1. Quality scan ────────────────────────────────────────────────────────────────────
	from alphax_grc_suite.api import quality

	risk = _new({"doctype": "GRC Risk", "title": f"{T} ownerless risk", "category": "Operational", "inherent_likelihood": "Unlikely",
		"inherent_impact": "Minor"})
	ctl = _new({"doctype": "GRC Control", "control_code": "V26-CTL-1", "title": f"{T} MFA for remote access", "status": "Implemented",
		"control_owner": owner})
	res = quality.scan()
	ok("scan runs with no failed rules", not res["failed_rules"], res["failed_rules"])
	ok("scan has 40+ rules", len(res["rules"]) >= 40, len(res["rules"]))
	hits = {(i["rule"], i["name"]) for i in res["issues"]}
	ok("ownerless risk flagged", ("risk_no_owner", risk.name) in hits)
	ok("implemented control without evidence flagged", ("control_active_no_evidence", ctl.name) in hits)
	ok("unmapped control flagged", ("control_not_mapped", ctl.name) in hits)
	ok("issues link to the right DocType", all(i["doctype"].startswith("GRC ") for i in res["issues"][:200]))
	only_err = quality.scan(severity="Error")
	ok("severity filter", all(i["severity"] == "Error" for i in only_err["issues"]))
	frappe.set_user(other)
	ok("owner-level user can scan", isinstance(quality.scan()["total"], int))
	frappe.set_user("Administrator")

	# ── 2. Crosswalk and projection ────────────────────────────────────────────────────────
	from alphax_grc_suite.grc_compliance.doctype.grc_requirement_mapping_set.grc_requirement_mapping_set import project_status

	ok("Equal + Implemented → Implemented", project_status([("Equal", "Implemented")]) == "Implemented")
	ok("Intersect + Implemented → Partial", project_status([("Intersect", "Implemented")]) == "Partially Implemented")
	ok("Subset + Not Implemented → no claim", project_status([("Subset", "Not Implemented")]) is None)
	ok("Equal + Not Implemented → Not Implemented", project_status([("Equal", "Not Implemented")]) == "Not Implemented")
	ok("best contribution wins", project_status([("Intersect", "Implemented"), ("Equal", "Implemented")]) == "Implemented")

	src_fw, tgt_fw = "ISO-27001-2022", "NCA-ECC-2"
	sreq = frappe.get_all("GRC Requirement", filters={"framework": src_fw, "is_group": 0}, fields=["name", "ref_id"], order_by="sequence, ref_id", limit=3)
	treq = frappe.get_all("GRC Requirement", filters={"framework": tgt_fw, "is_group": 0}, fields=["name", "ref_id"], order_by="sequence, ref_id", limit=4)
	raises("requirement from the wrong framework rejected", lambda: _new({"doctype": "GRC Requirement Mapping Set", "title": f"{T} bad",
		"source_framework": src_fw, "target_framework": tgt_fw,
		"mappings": [{"source_requirement": treq[0].name, "target_requirement": treq[1].name, "relationship": "Equal"}]}, mandatory=True))
	ms = _new({"doctype": "GRC Requirement Mapping Set", "title": f"{T} ISO to ECC", "source_framework": src_fw, "target_framework": tgt_fw,
		"mappings": [
			{"source_requirement": sreq[0].name, "target_requirement": treq[0].name, "relationship": "Equal"},
			{"source_requirement": sreq[1].name, "target_requirement": treq[1].name, "relationship": "Intersect"},
			{"source_requirement": sreq[2].name, "target_requirement": treq[2].name, "relationship": "Subset"},
			{"source_requirement": sreq[0].name, "target_requirement": treq[3].name, "relationship": "Equal"},
		]}, mandatory=True)
	ok("coverage computed", ms.mapped_targets == 4 and ms.coverage_pct > 0, (ms.mapped_targets, ms.coverage_pct))
	csv = "source_ref,target_ref,relationship,rationale\n" + f"{sreq[1].ref_id},{treq[0].ref_id},superset,test\nNOPE,{treq[0].ref_id},Equal,\n"
	f = _new({"doctype": "File", "file_name": "v26_xwalk.csv", "content": csv, "is_private": 1}, mandatory=True)
	imp = ms.import_csv(f.file_url)
	ok("CSV import adds valid rows and skips bad ones", imp["added"] == 1 and imp["skipped"] == 1, imp)
	src = _new({"doctype": "GRC Assessment", "title": f"{T} ISO source", "framework": src_fw, "status": "In Progress"}, mandatory=True)
	src.load_requirements(prefill=0)
	src.reload()
	stat = {sreq[0].name: "Implemented", sreq[1].name: "Implemented", sreq[2].name: "Not Implemented"}
	for it in src.items:
		if it.requirement in stat:
			it.status = stat[it.requirement]
			it.justification = "test"
	src.save()
	tgt = _new({"doctype": "GRC Assessment", "title": f"{T} ECC target", "framework": tgt_fw, "status": "In Progress"}, mandatory=True)
	tgt.load_requirements(prefill=0)
	tgt.reload()
	for it in tgt.items:
		if it.requirement == treq[3].name:
			it.status, it.justification = "Not Implemented", "manual answer"
	tgt.save()
	ms.reload()
	r = ms.project(src.name, tgt.name)
	tgt.reload()
	st = {it.requirement: it for it in tgt.items}
	ok("Equal carried as Implemented", st[treq[0].name].status == "Implemented" and src.name in (st[treq[0].name].projected_from or ""))
	ok("Intersect carried as Partially Implemented with note", st[treq[1].name].status == "Partially Implemented"
		and bool(st[treq[1].name].justification))
	ok("Subset gap not projected", st[treq[2].name].status in (None, "", "Not Assessed"))
	ok("manual answer kept without overwrite", st[treq[3].name].status == "Not Implemented" and r["kept"] == 1, r)
	r2 = ms.project(src.name, tgt.name, overwrite=1)
	tgt.reload()
	ok("overwrite replaces manual answer", {it.requirement: it.status for it in tgt.items}[treq[3].name] == "Implemented", r2)
	r3 = ms.project(src.name)
	ok("projection can create the target assessment", frappe.db.get_value("GRC Assessment", r3["target_assessment"], "framework") == tgt_fw)
	frappe.db.set_value("GRC Assessment", r3["target_assessment"], "title", f"{T} projected new")
	sug = ms.suggest_from_controls()
	ok("suggest from shared controls runs", isinstance(sug, int))

	# ── 3. Campaign ───────────────────────────────────────────────────────────────────────
	company = (frappe.get_all("Company", pluck="name", limit=1) or [None])[0]
	if company:
		first = {"target_type": "Company", "target": company}
	else:
		if not frappe.db.exists("GRC Client Profile", "V26-CLIENT"):
			_new({"doctype": "GRC Client Profile", "client_code": "V26-CLIENT", "client_name": "V26 Holding", "country": "Saudi Arabia",
				"sector": "Government"})
		first = {"target_type": "Client", "target": "V26-CLIENT"}
	ent = _new({"doctype": "GRC Auditable Entity", "entity_name": f"{T} Treasury", "entity_type": "Process"})
	camp = _new({"doctype": "GRC Assessment Campaign", "title": f"{T} ECC group campaign", "framework": tgt_fw, "due_date": add_days(nowdate(), 30),
		"targets": [first, {"target_type": "Auditable Entity", "target": ent.name}]}, mandatory=True)
	ok("target DocType resolved", camp.targets[1].target_doctype == "GRC Auditable Entity")
	made = camp.launch()
	camp.reload()
	ok("campaign creates one assessment per target", made == 2 and all(t.assessment for t in camp.targets) and camp.status == "Launched")
	ok("campaign assessments loaded requirements", frappe.db.get_value("GRC Assessment", camp.targets[0].assessment, "total_items") > 0)
	ok("re-launch adds nothing", camp.launch() == 0)
	camp.rollup()
	camp.reload()
	ok("roll-up computed", camp.last_rollup_on is not None and camp.targets[0].assessed_pct is not None)
	cmp = camp.domain_comparison()
	ok("domain comparison returns a series per target", len(cmp["series"]) == 2 and len(cmp["domains"]) > 0, len(cmp["domains"]))
	raises("duplicate target rejected", lambda: frappe.get_doc({"doctype": "GRC Assessment Campaign", "title": f"{T} dup", "framework": tgt_fw,
		"targets": [first, dict(first)]}).insert())

	# ── 4. Requirement assignment ─────────────────────────────────────────────────────────
	from alphax_grc_suite.api import assignments as A

	a_name = camp.targets[0].assessment
	doms = A.domains(a_name)
	ok("domains listed", len(doms) > 0)
	n = A.assign_domain(a_name, doms[0]["domain"], owner, answer_due=add_days(nowdate(), 7))
	ok("domain assigned", n > 0, n)
	frappe.set_user(owner)
	mine = A.my_requirements()
	ok("assignee sees their requirements", len(mine) == n and mine[0]["assessment_title"], len(mine))
	raises("partial answer needs an explanation", lambda: A.answer(mine[0]["name"], "Partially Implemented"))
	ans = A.answer(mine[0]["name"], "Implemented")
	ok("assignee answers without assessment write access", ans["status"] == "Implemented")
	ok("answered item drops off the open list", len(A.my_requirements()) == n - 1)
	frappe.set_user(other)
	raises("other user cannot answer", lambda: A.answer(mine[1]["name"] if len(mine) > 1 else mine[0]["name"], "Implemented"))
	frappe.set_user("Administrator")
	it = frappe.db.get_value("GRC Assessment Item", mine[0]["name"], ["answered_by", "status"], as_dict=True)
	ok("answer recorded with who answered", it.answered_by == owner and it.status == "Implemented")

	# graded audit result without a finding is a quality error
	adoc = frappe.get_doc("GRC Assessment", a_name)
	adoc.items[0].audit_result = "Major Nonconformity"
	adoc.save()
	hits = {(i["rule"], i["name"]) for i in quality.scan(area="Assessment")["issues"]}
	ok("nonconformity without finding flagged", ("item_nonconformity_no_finding", a_name) in hits)

	# ── 5. Threat intelligence ────────────────────────────────────────────────────────────
	from alphax_grc_suite.api import threat_intel as TI

	ok("KEV is P1", TI.compute_priority(5.0, kev=1)[0].startswith("P1"))
	ok("high EPSS is P2", TI.compute_priority(6.0, epss=0.4)[0].startswith("P2"))
	ok("CVSS 9 with high EPSS is P1", TI.compute_priority(9.8, epss=0.5)[0].startswith("P1"))
	ok("medium with tiny EPSS is P3", TI.compute_priority(5.0, epss=0.001)[0].startswith("P3"))
	ok("low is P4", TI.compute_priority(2.0)[0].startswith("P4"))
	due = add_days(nowdate(), 3)
	# the test feed is tiny: a sync delists everything else, so remember the real catalogue and restore it afterwards
	kev_before = frappe.get_all("GRC Security Advisory", filters={"known_exploited": 1}, pluck="name")
	feed = {"catalogVersion": "test.1", "vulnerabilities": [
		{"cveID": "CVE-2099-0001", "vendorProject": "Acme", "product": "VPN", "vulnerabilityName": "Acme VPN RCE", "dateAdded": nowdate(),
			"dueDate": due, "knownRansomwareCampaignUse": "Known", "requiredAction": "Patch", "shortDescription": "test", "cwes": ["CWE-78"]},
		{"cveID": "CVE-2099-0002", "vendorProject": "Acme", "product": "Mail", "vulnerabilityName": "Acme Mail", "dateAdded": nowdate(),
			"dueDate": due, "knownRansomwareCampaignUse": "Unknown"},
		{"cveID": "not-a-cve"}]}
	k = TI.upsert_kev(feed)
	ok("KEV feed imported", k["new"] == 2 and frappe.db.get_value("GRC Security Advisory", "CVE-2099-0001", "ransomware_use") == 1, k)
	v = _new({"doctype": "GRC Vulnerability", "title": f"{T} Acme VPN", "cve_id": "cve-2099-0001", "severity": "Medium",
		"status": "Open", "discovered_on": nowdate()}, mandatory=True)
	ok("vulnerability enriched from KEV", v.known_exploited == 1 and v.advisory == "CVE-2099-0001" and v.priority.startswith("P1"), v.priority)
	ok("KEV due date pulls remediation forward", str(v.due_date) == str(due), (v.due_date, due))
	v2 = _new({"doctype": "GRC Vulnerability", "title": f"{T} other", "cve_id": "CVE-2099-0003", "severity": "Medium", "status": "Open",
		"discovered_on": nowdate()}, mandatory=True)
	ok("non-KEV medium is P3", v2.priority.startswith("P3"), v2.priority)
	out = TI.sync(kev_feed={"catalogVersion": "test.2", "vulnerabilities": feed["vulnerabilities"][1:2]},
		epss_scores={"CVE-2099-0003": (0.62, 0.99)})
	v.reload(); v2.reload()
	ok("delisted CVE no longer known exploited", v.known_exploited == 0, out)
	ok("EPSS raises priority on sync", v2.epss_score == 0.62 and v2.priority.startswith("P2"), (v2.epss_score, v2.priority))
	ok("sync result stored", "KEV" in (frappe.db.get_single_value("GRC Settings", "ti_last_result") or ""))
	hits = {(i["rule"], i["name"]) for i in quality.scan(area="Vulnerability")["issues"]}
	TI.sync(kev_feed=feed, epss_scores={})
	hits = {(i["rule"], i["name"]) for i in quality.scan(area="Vulnerability")["issues"]}
	ok("open KEV vulnerability flagged by the scan", ("vulnerability_known_exploited", v.name) in hits)
	if kev_before:
		frappe.db.sql("update `tabGRC Security Advisory` set known_exploited = 1 where name in %s", (tuple(kev_before),))
	TI.refresh_vulnerabilities()
	frappe.db.commit()

	# ATT&CK
	ok("ATT&CK catalogue loaded", frappe.db.count("GRC ATTACK Technique") > 600 and frappe.db.count("GRC ATTACK Tactic") == 14 + 1)
	ctl.reload()
	ctl.append("attack_mitigations", {"mitigation": "M1032"})
	ctl.save()
	ok("mitigation lists its controls", "V26-CTL-1" in (frappe.db.get_value("GRC ATTACK Mitigation", "M1032", "controls") or ""))
	_new({"doctype": "GRC Threat", "threat_name": f"{T} Credential abuse", "attack_techniques": [{"technique": "T1110"}]}, mandatory=True)
	cov = TI.coverage()
	ok("technique partly covered by the control", cov["T1110"]["level"] >= 1 and "V26-CTL-1" in cov["T1110"]["controls"], cov["T1110"])
	ok("threat link marked", cov["T1110"]["threat"])
	mx = TI.attack_matrix()
	ok("matrix has every tactic", len(mx["tactics"]) == 15 and mx["summary"]["covered"] >= 1, mx["summary"])
	ok("matrix carries MITRE attribution", "MITRE" in (mx["attribution"] or ""))
	res = run_report("GRC ATTACK Coverage", filters={"only_threats": 1})
	ok("ATT&CK coverage report runs", any(r.get("technique") == "T1110" for r in res["result"]), len(res["result"]))

	# ── 6. Journeys ───────────────────────────────────────────────────────────────────────
	ok("six journeys seeded", frappe.db.count("GRC Journey Template") >= 6)
	j = frappe.get_doc({"doctype": "GRC Journey", "title": f"{T} ECC programme", "template": "NCA ECC-2 Compliance", "company": company,
		"journey_owner": mgr}).insert()
	ok("journey copies the steps", len(j.steps) >= 10 and j.steps[0].step_title_ar)
	ok("journey creates the readiness assessment", bool(j.assessment) and frappe.db.get_value("GRC Assessment", j.assessment, "framework") == tgt_fw)
	frappe.db.set_value("GRC Assessment", j.assessment, "title", f"{T} journey assessment")
	p = j.set_step(1, "Done")
	ok("progress moves when a step is done", p > 0 and j.steps[0].done_by == "Administrator", p)
	j.reload()
	for s in j.steps:
		s.status = "Done" if not s.optional else "Skipped"
	j.save()
	ok("journey completes at 100%", j.progress == 100 and j.status == "Completed")

	# ── 7. Responsibility matrix ──────────────────────────────────────────────────────────
	raises("two accountable rejected", lambda: frappe.get_doc({"doctype": "GRC Responsibility Matrix", "title": f"{T} bad",
		"activities": [{"activity": "x", "responsible": "IT", "accountable": "CISO, CEO"}]}).insert())
	raises("same actor R and C rejected", lambda: frappe.get_doc({"doctype": "GRC Responsibility Matrix", "title": f"{T} bad2",
		"activities": [{"activity": "x", "responsible": "IT", "accountable": "CISO", "consulted": "IT"}]}).insert())
	raci = frappe.get_doc({"doctype": "GRC Responsibility Matrix", "title": f"{T} RACI", "activities": [
		{"activity": "Patch servers", "responsible": "IT Ops", "accountable": "CISO", "consulted": "App owners", "informed": "Risk"},
		{"activity": "Approve exceptions", "responsible": "CISO", "accountable": "CEO", "informed": "Audit"}]}).insert()
	g = raci.grid()
	ok("RACI grid built", "IT Ops" in g["actors"] and g["rows"][0]["cells"][g["actors"].index("IT Ops")] == "R" and "A" in g["rows"][1]["cells"][g["actors"].index("CEO")], g)
	ok("RACI load counts R and A", g["load"]["CISO"] == 2, g["load"])
	raci.status = "Approved"
	raci.save()
	ok("approval stamped", raci.approved_by == "Administrator")
	ok("example matrix seeded", frappe.db.exists("GRC Responsibility Matrix", {"title": ["like", "%(example)%"]}))

	# ── 8. Contracts and fourth parties ───────────────────────────────────────────────────
	tp = _new({"doctype": "GRC Third Party", "party_name": f"{T} Cloud Host", "criticality": "Critical", "data_access": "Personal Data",
		"status": "Active", "fourth_parties": [{"party_name": "Sub DC", "service": "Colocation", "hosting_location": "Outside Kingdom"}]}, mandatory=True)
	ok("fourth party stored", len(tp.fourth_parties) == 1)
	c = frappe.get_doc({"doctype": "GRC Third Party Contract", "contract_title": f"{T} Hosting MSA", "third_party": tp.name, "is_outsourcing": 1,
		"is_material": 1, "service_criticality": "Critical", "start_date": add_days(nowdate(), -300), "end_date": add_days(nowdate(), 30),
		"notice_days": 60, "annual_value": 500000, "data_location": "Outside Kingdom"}).insert()
	ok("contract inside its notice window is Expiring", c.status == "Expiring", c.status)
	ok("safeguard gaps listed", "regulator not notified" in (c.gaps or "") and "no exit plan" in (c.gaps or ""), c.gaps)
	ok("third party contract end synced", str(frappe.db.get_value("GRC Third Party", tp.name, "contract_end")) == str(c.end_date))
	hits = {(i["rule"], i["name"]) for i in quality.scan(area="Third Party")["issues"]}
	ok("material outsourcing without notification flagged", ("material_outsourcing_not_notified", c.name) in hits)
	ok("critical third party never assessed flagged", ("third_party_critical_never_assessed", tp.name) in hits)
	ok("personal data without DPA flagged", ("third_party_personal_data_no_dpa", tp.name) in hits)
	c.regulator_notified_on, c.exit_plan = nowdate(), 1
	c.save()
	ok("gaps clear when fixed", "regulator not notified" not in (c.gaps or "") and "no exit plan" not in (c.gaps or ""), c.gaps)
	res = run_report("GRC Outsourcing Register", filters={"only_outsourcing": 1})
	row = next((r for r in res["result"] if r.get("name") == c.name), None)
	ok("outsourcing register lists the contract with concentration", row and row["concentration"] > 0, row)
	from alphax_grc_suite.grc_third_party.doctype.grc_third_party_contract.grc_third_party_contract import daily_status_refresh

	frappe.db.set_value("GRC Third Party Contract", c.name, "end_date", add_days(nowdate(), -1))
	daily_status_refresh()
	ok("daily job expires ended contracts", frappe.db.get_value("GRC Third Party Contract", c.name, "status") == "Expired")

	# ── 9. ISO context and objectives ─────────────────────────────────────────────────────
	frappe.get_doc({"doctype": "GRC Context Issue", "issue": f"{T} New PDPL regulations", "issue_type": "External",
		"category": "Legal and Regulatory"}).insert()
	frappe.get_doc({"doctype": "GRC Interested Party", "party": f"{T} SDAIA", "party_type": "Regulator", "relevance": "High",
		"needs": "PDPL compliance"}).insert()
	obj = frappe.get_doc({"doctype": "GRC Security Objective", "objective": f"{T} 100% MFA coverage", "measure": "Share of accounts with MFA",
		"target_date": add_days(nowdate(), -1), "status": "On Track", "progress": 140}).insert()
	ok("objective progress capped", obj.progress == 100)
	from alphax_grc_suite.grc_audit.doctype.grc_management_review.grc_management_review import context_inputs, render_inputs

	ci = context_inputs()
	ok("management review gets context inputs", ci["external"] >= 1 and ci["parties_high"] >= 1 and ci["overdue"] >= 1, ci)
	ok("context inputs render", "Context" in render_inputs({"kpis": {}, "readiness": [], "context": ci}))
	hits = {(i["rule"], i["name"]) for i in quality.scan(area="Governance")["issues"]}
	ok("overdue objective flagged", ("objective_overdue", obj.name) in hits)

	frappe.db.rollback()
	frappe.set_user("Administrator")
	_cleanup()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] for r in RESULTS if not r[0]]}
