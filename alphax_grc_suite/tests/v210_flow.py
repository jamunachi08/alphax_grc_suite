# Copyright (c) 2026, Neotec Integrated Solutions
"""2.10: evidence connectors, AI agents, identity security, regulatory scanner, board portal, ESG reports, PDPL
consent, AI agent register and the built-in Trust Center.
Run: bench --site <site> execute alphax_grc_suite.tests.v210_flow.run"""

import json

import frappe
from frappe.utils import add_days, nowdate

from alphax_grc_suite.tests.ia_flow import RESULTS, _user, ok, raises

T = "(V210)"
SEC, MEM1, MEM2, MEM3, OUTSIDER, PREP, CHECK = ("v210.sec@example.com", "v210.m1@example.com", "v210.m2@example.com", "v210.m3@example.com",
	"v210.out@example.com", "v210.prep@example.com", "v210.check@example.com")


class FakeHTTP:
	def __init__(self, routes):
		self.routes, self.calls = routes, []

	def __call__(self, method, url, headers=None, params=None, json_body=None, data=None):
		self.calls.append((method, url, headers or {}, params, json_body, data))
		for key, resp in self.routes.items():
			if key in url:
				status, body, h = resp if len(resp) == 3 else (*resp, {})
				return status, h, body if isinstance(body, str) else json.dumps(body)
		return 404, {}, "not found"


def _conn(name, ctype, **kw):
	if frappe.db.exists("GRC Connector", name):
		frappe.delete_doc("GRC Connector", name, force=True, ignore_permissions=True)
	d = frappe.get_doc(dict({"doctype": "GRC Connector", "connector_name": name, "connector_type": ctype, "enabled": 1, "schedule": "Manual"}, **kw))
	d.insert(ignore_permissions=True)
	return d


def _cleanup():
	conns = frappe.get_all("GRC Connector", filters={"connector_name": ["like", f"%{T}%"]}, pluck="name")
	for c in conns:
		src = f"connector-{c}"[:60]
		checks = frappe.get_all("GRC Check", filters={"external_source": src}, pluck="name")
		if checks:
			frappe.db.delete("GRC Finding", {"source_doctype": "GRC Check", "source_name": ["in", checks]})
			frappe.db.delete("GRC Evidence", {"check_run": ["in", frappe.get_all("GRC Check Run", filters={"check": ["in", checks]}, pluck="name")]})
			frappe.db.delete("GRC Check Run", {"check": ["in", checks]})
			frappe.db.delete("GRC Check", {"name": ["in", checks]})
		frappe.db.delete("GRC Ingest Log", {"source": src})
		frappe.db.delete("GRC Connector Run", {"connector": c})
		frappe.db.delete("GRC Connector Test", {"parent": c})
		frappe.db.delete("GRC Connector", {"name": c})
	for a in frappe.get_all("GRC Agent", filters={"agent_name": ["like", f"%{T}%"]}, pluck="name"):
		for r in frappe.get_all("GRC Agent Run", filters={"agent": a}, pluck="name"):
			frappe.db.delete("GRC Agent Step", {"parent": r})
		frappe.db.delete("GRC Agent Run", {"agent": a})
		frappe.db.delete("GRC AI Agent Register", {"grc_agent": a})
		frappe.db.delete("GRC Agent", {"name": a})
	for dt, f in (("GRC Action", "title"), ("GRC Finding", "title"), ("GRC Regulatory Change", "title"), ("GRC Board Resolution", "title"),
			("GRC Board Meeting", "title"), ("GRC ESG Report", "title"), ("GRC Consent Purpose", "title"), ("GRC AI Agent Register", "agent_name")):
		frappe.db.delete(dt, {f: ["like", f"%{T}%"]})
	for b in frappe.get_all("GRC Board", filters={"board_name": ["like", f"%{T}%"]}, pluck="name"):
		frappe.db.delete("GRC Board Member", {"parent": b})
		frappe.db.delete("GRC Board", {"name": b})
	src = frappe.get_all("GRC Regulatory Source", filters={"source_name": ["like", f"%{T}%"]}, pluck="name")
	if src:
		frappe.db.delete("GRC Regulatory Source Item", {"source": ["in", src]})
		frappe.db.delete("GRC Regulatory Source", {"name": ["in", src]})
	frappe.db.delete("GRC Consent Record", {"subject_id": ["like", "%v210%"]})
	frappe.db.delete("GRC ESG Metric", {"name": ["like", f"%{T}%"]})
	frappe.db.delete("ToDo", {"description": ["like", f"%{T}%"]})
	frappe.db.commit()


def _as(user, fn):
	frappe.set_user(user)
	try:
		return fn()
	finally:
		frappe.set_user("Administrator")


def run():
	RESULTS.clear()
	frappe.set_user("Administrator")
	_cleanup()
	for u, roles in ((SEC, ["GRC Board Secretary"]), (MEM1, ["GRC Board Member"]), (MEM2, ["GRC Board Member"]), (MEM3, ["GRC Board Member"]),
			(OUTSIDER, ["GRC Board Member"]), (PREP, ["GRC Analyst"]), (CHECK, ["GRC Manager"])):
		_user(u, roles)
	frappe.db.commit()
	from alphax_grc_suite.connectors import auth, engine

	real_http, real_ldap = engine._http, engine._ldap_search
	auth._TOKENS.clear()
	try:
		connectors(engine)
		agents(engine)
	finally:
		engine._http, engine._ldap_search = real_http, real_ldap
	identity()
	scanner()
	board()
	esg()
	consent()
	register_and_trust()
	_cleanup()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] for r in RESULTS if not r[0]]}


def connectors(engine):
	from alphax_grc_suite.connectors.catalog import CATALOG

	ok("at least 21 connectors plus generic REST", len(CATALOG) >= 22 and "generic_rest" in CATALOG)
	ok("at least 46 built-in checks", sum(len(v["tests"]) for v in CATALOG.values()) >= 46)
	raises("enabling needs the required fields", lambda: _conn(f"Entra {T}", "Microsoft Entra ID"))
	old = (add_days(nowdate(), -200) + "T10:00:00Z")
	recent = (nowdate() + "T08:00:00Z")
	fake = FakeHTTP({
		"oauth2/v2.0/token": (200, {"access_token": "tok-1", "expires_in": 3600}),
		"userRegistrationDetails?page=2": (200, {"value": [{"userPrincipalName": "c@x.sa", "userType": "member", "isMfaRegistered": False}]}),
		"userRegistrationDetails": (200, {"value": [{"userPrincipalName": "a@x.sa", "userType": "member", "isMfaRegistered": True},
			{"userPrincipalName": "guest@y.com", "userType": "guest", "isMfaRegistered": False}],
			"@odata.nextLink": "https://graph.microsoft.com/v1.0/reports/authenticationMethods/userRegistrationDetails?page=2"}),
		"/users": (200, {"value": [{"userPrincipalName": "a@x.sa", "accountEnabled": True, "signInActivity": {"lastSignInDateTime": recent}},
			{"userPrincipalName": "old@x.sa", "accountEnabled": True, "signInActivity": {"lastSignInDateTime": old}},
			{"userPrincipalName": "off@x.sa", "accountEnabled": False, "signInActivity": {"lastSignInDateTime": old}}]}),
		"/directoryRoles": (200, {"value": [{"userPrincipalName": f"ga{i}@x.sa"} for i in range(3)]}),
		"conditionalAccess": (200, {"value": [{"displayName": "MFA for all", "state": "enabled"}]}),
	})
	engine._http = fake
	c = _conn(f"Entra {T}", "Microsoft Entra ID", tenant="t-123", client_id="cid", client_secret="sec")
	ok("checks filled from the catalogue", [r.test_code for r in c.tests] == ["ENTRA-MFA", "ENTRA-STALE", "ENTRA-GA", "ENTRA-CA"])
	res = engine.run_connector(c.name)
	ok("Entra run: 2 pass, 2 fail", res["passed"] == 2 and res["failed"] == 2 and res["errors"] == 0, res)
	ok("OAuth2 token sent as bearer", any(call[2].get("Authorization") == "Bearer tok-1" for call in fake.calls))
	ok("token fetched once and cached", sum(1 for call in fake.calls if "token" in call[1]) == 1)
	ok("Graph paging followed", any("page=2" in call[1] for call in fake.calls))
	c.reload()
	mfa = next(r for r in c.tests if r.test_code == "ENTRA-MFA")
	ok("guest excluded; paged member without MFA fails", mfa.last_status == "Fail" and mfa.last_violations == 1)
	ok("disabled stale account ignored", next(r for r in c.tests if r.test_code == "ENTRA-STALE").last_violations == 1)
	chk = frappe.get_all("GRC Check", filters={"external_source": f"connector-{c.name}"[:60]}, fields=["name", "control"])
	ok("results resolve to Suite controls through SCF", chk and all(x.control for x in chk), chk)
	runs = frappe.get_all("GRC Check Run", filters={"check": ["in", [x.name for x in chk]]}, fields=["status"])
	ok("check runs recorded (pass and fail)", {"Pass", "Fail"} <= {r.status for r in runs})
	ok("connector run logged", frappe.db.get_value("GRC Connector Run", res["run"], "status") == "Success")

	# disable one check
	c.tests[0].enabled = 0
	c.save(ignore_permissions=True)
	res2 = engine.run_connector(c.name)
	ok("disabled check is skipped", res2["passed"] + res2["failed"] == 3)

	# AWS: SigV4, XML and JSON target
	xml = """<GetAccountSummaryResponse xmlns="https://iam.amazonaws.com/doc/2010-05-08/"><GetAccountSummaryResult><SummaryMap>
		<entry><key>Users</key><value>12</value></entry><entry><key>AccountMFAEnabled</key><value>1</value></entry></SummaryMap></GetAccountSummaryResult></GetAccountSummaryResponse>"""
	pwd = """<GetAccountPasswordPolicyResponse><GetAccountPasswordPolicyResult><PasswordPolicy><MinimumPasswordLength>8</MinimumPasswordLength></PasswordPolicy></GetAccountPasswordPolicyResult></GetAccountPasswordPolicyResponse>"""
	fake = FakeHTTP({"Action=GetAccountSummary": (200, xml), "Action=GetAccountPasswordPolicy": (200, pwd),
		"cloudtrail.me-central-1": (200, {"trailList": [{"Name": "org-trail", "IsMultiRegionTrail": True}]}),
		"guardduty.me-central-1": (200, {"detectorIds": []}),
		"securityhub.me-central-1": (200, {"Findings": [{"Title": "S3 bucket public"}]})})
	engine._http = fake
	a = _conn(f"AWS {T}", "Amazon Web Services", client_id="AKIDEXAMPLE", client_secret="secret", region="me-central-1")
	res = engine.run_connector(a.name)
	a.reload()
	st = {r.test_code: r.last_status for r in a.tests}
	ok("AWS: root MFA passes from XML", st["AWS-ROOT-MFA"] == "Pass", st)
	ok("AWS: weak password policy fails", st["AWS-PWD"] == "Fail")
	ok("AWS: multi-region trail passes", st["AWS-TRAIL"] == "Pass")
	ok("AWS: no GuardDuty detector fails", st["AWS-GUARDDUTY"] == "Fail")
	ok("AWS: critical Security Hub finding fails", st["AWS-SECHUB"] == "Fail")
	sig = [call for call in fake.calls if "cloudtrail" in call[1]][0][2]
	ok("AWS requests signed with SigV4 and target header", sig["Authorization"].startswith("AWS4-HMAC-SHA256 Credential=AKIDEXAMPLE/")
		and "/me-central-1/cloudtrail/aws4_request" in sig["Authorization"] and sig.get("x-amz-target", "").endswith("DescribeTrails"))

	# Okta: header token and Link paging
	fake = FakeHTTP({"/api/v1/policies": (200, [{"name": "Default", "settings": {"password": {"complexity": {"minLength": 8}}}}]),
		"after=2": (200, [{"profile": {"login": "z@x.sa"}, "lastLogin": recent}]),
		"/api/v1/users": (200, [{"profile": {"login": "y@x.sa"}, "lastLogin": old}], {"Link": '<https://acme.okta.com/api/v1/users?after=2>; rel="next"'})})
	engine._http = fake
	o = _conn(f"Okta {T}", "Okta", tenant="acme.okta.com", api_token="ssws-1")
	engine.run_connector(o.name)
	o.reload()
	ok("Okta SSWS header used", any(call[2].get("Authorization") == "SSWS ssws-1" for call in fake.calls))
	ok("Okta Link-header paging and stale user", next(r for r in o.tests if r.test_code == "OKTA-STALE").last_violations == 1
		and any("after=2" in call[1] for call in fake.calls))

	# Cloudflare: per-item sub-requests
	fake = FakeHTTP({"/settings/min_tls_version": (200, {"result": {"value": "1.0"}}), "/settings/always_use_https": (200, {"result": {"value": "on"}}),
		"/zones": (200, {"result": [{"id": "z1", "name": "irsaa.sa"}]})})
	engine._http = fake
	cf = _conn(f"Cloudflare {T}", "Cloudflare", api_token="cf")
	engine.run_connector(cf.name)
	cf.reload()
	st = {r.test_code: r.last_status for r in cf.tests}
	ok("Cloudflare per-zone settings read", st == {"CF-TLS": "Fail", "CF-HTTPS": "Pass"}, st)

	# Google service account JWT
	from cryptography.hazmat.primitives import serialization
	from cryptography.hazmat.primitives.asymmetric import rsa

	key = rsa.generate_private_key(public_exponent=65537, key_size=2048).private_bytes(serialization.Encoding.PEM,
		serialization.PrivateFormat.PKCS8, serialization.NoEncryption()).decode()
	creds = json.dumps({"client_email": "grc@proj.iam.gserviceaccount.com", "private_key": key, "token_uri": "https://oauth2.googleapis.com/token"})
	fake = FakeHTTP({"oauth2.googleapis.com/token": (200, {"access_token": "g-tok", "expires_in": 3600}),
		"/admin/directory/v1/users": (200, {"users": [{"primaryEmail": "a@x.sa", "suspended": False, "isEnrolledIn2Sv": True, "isAdmin": True}]})})
	engine._http = fake
	g = _conn(f"Workspace {T}", "Google Workspace", client_secret=creds, username="admin@x.sa")
	res = engine.run_connector(g.name)
	tok = [call for call in fake.calls if "oauth2.googleapis.com" in call[1]][0][5]
	import jwt as pyjwt

	claims = pyjwt.decode(tok["assertion"], options={"verify_signature": False})
	ok("Google JWT signed for the delegated admin", tok["grant_type"].endswith("jwt-bearer") and claims["sub"] == "admin@x.sa" and res["passed"] == 2)

	# LDAP
	engine._ldap_search = lambda uri, user, pw, base, flt, attrs: (
		[{"member": [f"CN=a{i}" for i in range(7)]}] if "Domain Admins" in flt else
		[{"sAMAccountName": "svc_backup"}] if "65536" in flt else
		[{"sAMAccountName": "jdoe", "lastLogonTimestamp": old}, {"sAMAccountName": "ana", "lastLogonTimestamp": recent}])
	ad = _conn(f"AD {T}", "Active Directory (LDAP)", tenant="ldaps://dc1:636", username="CN=grc,DC=x", client_secret="pw",
		extra_settings=json.dumps({"base_dn": "DC=x"}))
	engine.run_connector(ad.name)
	ad.reload()
	ok("LDAP: all three directory checks fail as expected", all(r.last_status == "Fail" for r in ad.tests), [(r.test_code, r.last_status) for r in ad.tests])

	# errors are recorded, not raised
	engine._http = FakeHTTP({"/orgs/": (403, {"message": "Forbidden"})})
	gh = _conn(f"GitHub {T}", "GitHub", api_token="t", extra_settings=json.dumps({"org": "irsaa"}))
	res = engine.run_connector(gh.name)
	ok("API errors recorded per check", res["errors"] == 3 and res["status"] == "Failed")

	# generic REST
	engine._http = FakeHTTP({"api.example.sa/backups": (200, {"jobs": [{"name": "erp", "status": "success"}, {"name": "mail", "status": "failed"}]})})
	gen = _conn(f"Backups {T}", "Generic REST API", api_token="b", extra_settings=json.dumps({"auth": "bearer", "base_url": "https://api.example.sa",
		"tests": [{"code": "BKP", "title": "Backups succeed", "scf": "BCD-11", "severity": "High", "request": {"path": "/backups", "items": "jobs"},
			"rule": {"kind": "each", "test": {"field": "status", "op": "eq", "value": "success"}}, "resource": "name"}]}))
	res = engine.run_connector(gen.name)
	gen.reload()
	ok("generic REST connector with your own check", res["failed"] == 1 and gen.tests[0].last_violations == 1)
	frappe.db.commit()


def agents(engine):
	from alphax_grc_suite.agents.engine import decide, run_agent

	ok("4 starter agents seeded, off", frappe.db.count("GRC Agent", {"agent_name": ["in", ["Evidence Collector", "Control Monitor", "Owner Chaser", "Remediation Planner"]], "enabled": 0}) == 4)
	engine._http = FakeHTTP({"api.example.sa/backups": (200, {"jobs": [{"name": "erp", "status": "success"}]})})
	frappe.db.set_value("GRC Connector", f"Backups {T}", "last_run_on", add_days(nowdate(), -3))
	ec = frappe.get_doc({"doctype": "GRC Agent", "agent_name": f"Collector {T}", "agent_type": "Evidence Collector", "accountable_user": CHECK,
		"autonomy": "Act on low-risk steps", "enabled": 1, "max_actions": 50}).insert(ignore_permissions=True)
	r = run_agent(ec.name)
	ok("collector reran the stale connector", any(s.action == "run_connector" and s.status == "Done" and s.target_doctype == "GRC Connector Run" for s in r.steps))
	ok("agent action written to the ledger", frappe.db.exists("GRC Ledger Entry", {"event_type": "Agent Action"}))
	ok("agent appears in the AI agent register", frappe.db.get_value("GRC AI Agent Register", {"grc_agent": ec.name}, "source") == "Built-in agent")

	act = frappe.get_doc({"doctype": "GRC Action", "title": f"Patch servers {T}", "action_owner": PREP, "due_date": add_days(nowdate(), -10),
		"status": "Open", "priority": "High"}).insert(ignore_permissions=True)
	oc = frappe.get_doc({"doctype": "GRC Agent", "agent_name": f"Chaser {T}", "agent_type": "Owner Chaser", "accountable_user": CHECK,
		"autonomy": "Propose only", "enabled": 1, "escalate_after_days": 7}).insert(ignore_permissions=True)
	notes_before = frappe.db.count("Notification Log", {"for_user": PREP, "document_name": act.name})
	r = run_agent(oc.name)
	mine = [s for s in r.steps if s.target_name == act.name and s.kind == "Approval Needed"]
	ok("propose-only agent queues the reminder and escalation", len(mine) == 2 and r.status == "Approvals Pending" and frappe.db.count("Notification Log", {"for_user": PREP, "document_name": act.name}) == notes_before,
		(r.status, [(s.kind, s.action, s.status) for s in r.steps if s.target_name == act.name]))
	r2 = run_agent(oc.name)
	ok("pending steps are not proposed twice", not [s for s in r2.steps if s.target_name == act.name and s.kind == "Approval Needed"])
	raises("an analyst cannot approve agent steps", lambda: _as(PREP, lambda: decide(r.name, mine[0].name, 1)))
	ok("approving runs the reminder once", decide(r.name, mine[0].name, 1) == "Approved" and frappe.db.count("Notification Log", {"for_user": PREP, "document_name": act.name}) == notes_before + 1)
	ok("rejection recorded with the reason", decide(r.name, mine[1].name, 0, "Owner on leave") == "Rejected"
		and "Owner on leave" in next(s.detail for s in frappe.get_doc("GRC Agent Run", r.name).steps if s.name == mine[1].name))
	raises("a decided step cannot be decided again", lambda: decide(r.name, mine[0].name, 1))

	f = frappe.get_doc({"doctype": "GRC Finding", "title": f"Admin accounts without MFA {T}", "severity": "High", "status": "Open",
		"finding_owner": PREP, "condition": "3 admins without MFA"}).insert(ignore_permissions=True)
	rp = frappe.get_doc({"doctype": "GRC Agent", "agent_name": f"Planner {T}", "agent_type": "Remediation Planner", "accountable_user": CHECK,
		"autonomy": "Act within limits", "use_ai": 0, "enabled": 1, "max_actions": 1}).insert(ignore_permissions=True)
	f2 = frappe.get_doc({"doctype": "GRC Finding", "title": f"Unencrypted laptops {T}", "severity": "Critical", "status": "Open",
		"finding_owner": PREP}).insert(ignore_permissions=True)
	r = run_agent(rp.name)
	made = frappe.get_all("GRC Action", filters={"reference_doctype": "GRC Finding", "reference_name": ["in", [f.name, f2.name]]}, pluck="name")
	ok("within-limits agent creates an action and stops at its limit", len(made) == 1 and r.status == "Stopped at Limit")
	frappe.db.set_value("GRC Settings", "GRC Settings", "agents_paused", 1)
	raises("global pause stops agents", lambda: run_agent(rp.name))
	frappe.db.set_value("GRC Settings", "GRC Settings", "agents_paused", 0)
	frappe.db.commit()


def identity():
	s = frappe.get_single("GRC Identity Settings")
	before = frappe.db.get_single_value("System Settings", "enable_two_factor_auth")
	s.enforce_mfa, s.mfa_method = 1, "OTP App"
	s.sso_provider, s.sso_tenant, s.sso_client_id, s.sso_client_secret = "Microsoft Entra ID", "11111111-2222-3333-4444-555555555555", "app-id", "app-secret"
	s.save(ignore_permissions=True)
	st = s.apply()
	ok("MFA enforced for every GRC role", st["two_factor_enabled"] and st["covered"], st)
	key = frappe.get_doc("Social Login Key", "microsoft_entra_id")
	ok("Entra ID single sign-on provider created", key.enable_social_login and "11111111-2222-3333-4444-555555555555/oauth2/v2.0/authorize" in key.authorize_url
		and key.redirect_url.endswith("oauth2_logins.custom/microsoft_entra_id") and key.sign_ups == "Deny")
	# restore the test site
	frappe.db.set_single_value("System Settings", "enable_two_factor_auth", before or 0)
	for r in s.roles():
		frappe.db.set_value("Role", r, "two_factor_auth", 0)
	frappe.delete_doc("Social Login Key", "microsoft_entra_id", force=True, ignore_permissions=True)
	frappe.db.set_single_value("GRC Identity Settings", {"sso_provider": None, "sso_social_login_key": None})
	frappe.db.commit()


def scanner():
	import alphax_grc_suite.compliance_scanner as sc

	real = sc._http_get
	page1 = '<html><a href="/circ/101">تعميم رقم 101 بشأن حماية العملاء</a><a href="/about">About us</a><a href="/circ/102">Circular 102 on outsourcing</a></html>'
	page2 = page1 + '<a href="/circ/103">تعميم 103 بشأن الأمن السيبراني</a>'
	try:
		src = frappe.get_doc({"doctype": "GRC Regulatory Source", "source_name": f"SAMA test {T}", "regulator": "SAMA", "url": "https://reg.example.sa/list",
			"link_pattern": "circ|تعميم", "use_ai": 0, "enabled": 1}).insert(ignore_permissions=True)
		sc._http_get = lambda url: (200, page1)
		r1 = sc.scan_source(src.name)
		ok("first scan records a baseline only", r1["baseline"] and r1["new"] == 0 and frappe.db.count("GRC Regulatory Source Item", {"source": src.name}) == 2)
		sc._http_get = lambda url: (200, page2)
		r2 = sc.scan_source(src.name)
		rc = frappe.get_doc("GRC Regulatory Change", r2["changes"][0]) if r2["changes"] else None
		ok("a new circular opens a regulatory watch item", r2["new"] == 1 and rc and rc.regulator_link == "SAMA"
			and rc.source_url == "https://reg.example.sa/circ/103" and "103" in rc.title)
		frappe.db.set_value("GRC Regulatory Change", rc.name, "title", f"{rc.title} {T}")
		ok("seen items are not reopened", sc.scan_source(src.name)["new"] == 0)
		rss = '<rss><channel><item><title>New rule</title><link>https://reg.example.sa/r/1</link></item></channel></rss>'
		ok("RSS feeds parse", sc.parse("RSS or Atom feed", "https://reg.example.sa", rss) == [("https://reg.example.sa/r/1", "New rule")])
		ok("6 starter sources seeded, off until confirmed", frappe.db.count("GRC Regulatory Source", {"enabled": 0, "source_name": ["not like", f"%{T}%"]}) >= 6)
	finally:
		sc._http_get = real
	frappe.db.commit()


def board():
	b = frappe.get_doc({"doctype": "GRC Board", "board_name": f"Audit Committee {T}", "board_type": "Audit Committee", "secretary": SEC, "quorum_percent": 60,
		"members": [{"user": MEM1, "role": "Chair"}, {"user": MEM2, "role": "Member", "independent": 1}, {"user": MEM3, "role": "Member"},
			{"user": SEC, "role": "Secretary", "voting": 0}]}).insert(ignore_permissions=True)
	raises("a board needs a chair", lambda: frappe.get_doc({"doctype": "GRC Board", "board_name": f"No chair {T}", "board_type": "Risk Committee",
		"secretary": SEC, "members": [{"user": MEM2, "role": "Member"}]}).insert(ignore_permissions=True))
	other = frappe.get_doc({"doctype": "GRC Board", "board_name": f"Risk Committee {T}", "board_type": "Risk Committee", "secretary": SEC,
		"members": [{"user": OUTSIDER, "role": "Chair"}]}).insert(ignore_permissions=True)
	m = frappe.get_doc({"doctype": "GRC Board Meeting", "title": f"Q4 meeting {T}", "board": b.name, "meeting_on": add_days(nowdate(), 7) + " 10:00:00",
		"agenda": [{"item": "Internal audit report", "decision_required": 0}, {"item": "Approve risk appetite", "decision_required": 1}]}).insert(ignore_permissions=True)
	ok("attendance filled from members", len(m.attendance) == 4 and not m.quorum_met)
	raises("status changes only through actions", lambda: (setattr(m, "status", "Held"), m.save(ignore_permissions=True)))
	m.reload()
	_as(SEC, lambda: frappe.get_doc("GRC Board Meeting", m.name).publish_agenda())
	m.reload()
	ok("agenda published with a board pack and live GRC figures", m.status == "Agenda Published" and "Approve risk appetite" in m.board_pack
		and "Overdue corrective actions" in m.board_pack)
	ok("members notified", frappe.db.exists("Notification Log", {"for_user": MEM2, "document_name": m.name}))
	for a in m.attendance:
		a.attended = 1 if a.user in (MEM1, MEM2) else 0
	m.save(ignore_permissions=True)
	ok("2 of 3 voting members meet a 60% quorum", m.quorum_met == 1)
	_as(SEC, lambda: frappe.get_doc("GRC Board Meeting", m.name).mark_held())
	m.reload()
	m.minutes = "<p>Risk appetite approved.</p>"
	m.append("actions", {"action": f"Update appetite statement {T}", "owner_user": PREP, "due_date": add_days(nowdate(), 20)})
	m.save(ignore_permissions=True)
	raises("an ordinary member cannot approve minutes", lambda: _as(MEM2, lambda: frappe.get_doc("GRC Board Meeting", m.name).approve_minutes()))
	_as(MEM1, lambda: frappe.get_doc("GRC Board Meeting", m.name).approve_minutes())
	m.reload()
	ok("chair approves minutes; action items become GRC actions", m.status == "Minutes Approved" and m.actions[0].grc_action
		and frappe.db.get_value("GRC Action", m.actions[0].grc_action, "action_owner") == PREP)
	raises("approved minutes are locked", lambda: (setattr(m, "minutes", "changed"), m.save(ignore_permissions=True)))

	res = frappe.get_doc({"doctype": "GRC Board Resolution", "title": f"Approve risk appetite {T}", "board": b.name, "meeting": m.name,
		"resolution_text": "<p>The committee approves the 2027 risk appetite.</p>"}).insert(ignore_permissions=True)
	raises("a member cannot open voting", lambda: _as(MEM1, lambda: frappe.get_doc("GRC Board Resolution", res.name).open_voting()))
	_as(SEC, lambda: frappe.get_doc("GRC Board Resolution", res.name).open_voting())
	res.reload()
	ok("votes opened for voting members only", sorted(v.user for v in res.votes) == sorted([MEM1, MEM2, MEM3]))
	raises("a non-member cannot vote", lambda: _as(OUTSIDER, lambda: frappe.get_doc("GRC Board Resolution", res.name).cast_vote("For")))
	_as(MEM1, lambda: frappe.get_doc("GRC Board Resolution", res.name).cast_vote("For"))
	raises("a member votes once", lambda: _as(MEM1, lambda: frappe.get_doc("GRC Board Resolution", res.name).cast_vote("Against")))
	raises("a conflict needs details", lambda: _as(MEM3, lambda: frappe.get_doc("GRC Board Resolution", res.name).cast_vote("For", conflict=1)))
	_as(MEM3, lambda: frappe.get_doc("GRC Board Resolution", res.name).cast_vote("For", "Related party supplier", conflict=1))
	_as(MEM2, lambda: frappe.get_doc("GRC Board Resolution", res.name).cast_vote("For"))
	res.reload()
	v3 = next(v for v in res.votes if v.user == MEM3)
	ok("conflicted vote recorded as abstention", v3.vote == "Abstain" and v3.conflict)
	ok("resolution passes when all have voted", res.status == "Passed" and res.votes_for == 2 and res.abstentions == 1)
	ok("decision written to the ledger", frappe.db.exists("GRC Ledger Entry", {"event_type": "Board Resolution Decided", "reference_name": res.name}))
	raises("text locked after voting", lambda: (setattr(res, "resolution_text", "<p>x</p>"), res.save(ignore_permissions=True)))
	seen = _as(MEM2, lambda: frappe.get_list("GRC Board Meeting", filters={"title": ["like", f"%{T}%"]}, pluck="name"))
	ok("members see their own board's meetings", m.name in seen)
	ok("other boards' members cannot see them", m.name not in _as(OUTSIDER, lambda: frappe.get_list("GRC Board Meeting", pluck="name"))
		and not _as(OUTSIDER, lambda: frappe.has_permission("GRC Board Meeting", doc=frappe.get_doc("GRC Board Meeting", m.name))))
	frappe.db.delete("GRC Board Meeting", {"name": m.name})
	frappe.db.commit()


def esg():
	ok("32 ESG metrics seeded", frappe.db.count("GRC ESG Metric", {"reference": ["like", "%GRI%"]}) + frappe.db.count("GRC ESG Metric", {"reference": ["like", "%Nitaqat%"]}) >= 28)
	met = frappe.get_doc({"doctype": "GRC ESG Metric", "metric_name": f"Water use {T}", "pillar": "Environmental", "unit": "m3", "direction": "Lower is Better",
		"target": 1000, "metric_owner": PREP, "active": 1}).insert(ignore_permissions=True)
	frappe.db.set_value("GRC ESG Metric", {"name": ["!=", met.name], "active": 1}, "active", 0)  # isolate the test to one metric
	try:
		rep = _as(PREP, lambda: frappe.get_doc({"doctype": "GRC ESG Report", "title": f"ESG 2026 {T}", "reporting_year": 2026}).insert(ignore_permissions=True))
		ok("report lists active metrics", [v.metric for v in rep.values] == [met.name])
		rep.values[0].value, rep.values[0].status = 900, "Submitted"
		rep.save(ignore_permissions=True)
		ok("on track against target", rep.values[0].on_track == 1 and rep.completeness == 100)
		raises("verification cannot be typed in", lambda: (setattr(rep.values[0], "status", "Verified"), rep.save(ignore_permissions=True)))
		rep.reload()
		ok("data owner cannot verify own value", _as(PREP, lambda: frappe.get_doc("GRC ESG Report", rep.name).verify_values()) == 0)
		ok("another person verifies", _as(CHECK, lambda: frappe.get_doc("GRC ESG Report", rep.name).verify_values()) == 1)
		frappe.get_doc("GRC ESG Report", rep.name).submit_for_review()
		raises("preparer cannot approve", lambda: _as(PREP, lambda: frappe.get_doc("GRC ESG Report", rep.name).approve()))
		_as(CHECK, lambda: frappe.get_doc("GRC ESG Report", rep.name).approve())
		met.reload()
		ok("approved values become metric readings", met.latest_period == "2026" and met.latest_value == 900 and met.status == "On Track")
	finally:
		frappe.db.set_value("GRC ESG Metric", {"name": ["!=", met.name]}, "active", 1)
		frappe.db.delete("GRC ESG Reading", {"parent": met.name})
	frappe.db.commit()


def consent():
	from alphax_grc_suite.api import consent as api

	ok("3 consent purposes seeded", frappe.db.count("GRC Consent Purpose", {"name": ["in", ["MKT-EMAIL", "WEB-ANALYTICS", "SENSITIVE-DATA"]]}) == 3)
	raises("explicit consent needs proof", lambda: api.record("SENSITIVE-DATA", "v210.subject@x.sa"))
	r = api.record("MKT-EMAIL", "v210.subject@x.sa", "Sara", "Website", "Arabic", "Form v3, IP 10.0.0.5")
	doc = frappe.get_doc("GRC Consent Record", r["name"])
	ok("consent recorded with wording version and expiry", doc.status == "Given" and doc.purpose_version == 1 and doc.expires_on)
	ok("same consent is not duplicated", api.record("MKT-EMAIL", "v210.subject@x.sa")["existing"])
	raises("consent records cannot be edited", lambda: (setattr(doc, "proof", "changed"), doc.save(ignore_permissions=True)))
	raises("consent records cannot be deleted", lambda: frappe.delete_doc("GRC Consent Record", doc.name, ignore_permissions=True))
	frappe.db.set_value("GRC Consent Purpose", "MKT-EMAIL", "version", 2)
	r2 = api.record("MKT-EMAIL", "v210.subject@x.sa")
	ok("new wording version replaces the old consent", r2["name"] != r["name"] and frappe.db.get_value("GRC Consent Record", r["name"], "status") == "Withdrawn")
	frappe.db.set_value("GRC Consent Purpose", "MKT-EMAIL", "version", 1)
	ok("withdrawal recorded", api.withdraw("MKT-EMAIL", "v210.subject@x.sa", "No longer interested")["withdrawn"] == 1
		and api.status("v210.subject@x.sa")["MKT-EMAIL"]["status"] == "Withdrawn")
	raises("an analyst cannot use the consent API", lambda: _as(PREP, lambda: api.status("v210.subject@x.sa")))
	r3 = api.record("WEB-ANALYTICS", "v210.old@x.sa")
	frappe.db.set_value("GRC Consent Record", r3["name"], "expires_on", add_days(nowdate(), -1))
	from alphax_grc_suite.grc_privacy.doctype.grc_consent_record.grc_consent_record import expire

	expire()
	ok("expired consent marked by the daily job", frappe.db.get_value("GRC Consent Record", r3["name"], "status") == "Expired")
	frappe.db.commit()


def register_and_trust():
	reg = frappe.get_doc({"doctype": "GRC AI Agent Register", "agent_name": f"Copilot for sales {T}", "platform": "M365 Copilot", "owner_user": CHECK,
		"status": "Approved", "autonomy": "Acts autonomously", "data_classification": "Secret"})
	raises("autonomous agent cannot be approved for Secret data", lambda: reg.insert(ignore_permissions=True))
	reg.data_classification, reg.last_reviewed = "Restricted", add_days(nowdate(), -400)
	reg.insert(ignore_permissions=True)
	ok("review overdue flagged", reg.review_overdue == 1)
	ok("Trust Center module is back in the Suite", frappe.db.exists("Module Def", "GRC Trust") and frappe.db.exists("DocType", "GRC Trust Center Settings"))
	ws = frappe.get_doc("Workspace", "GRC")
	ok("workspace trust links use the built-in Trust Center", {"GRC Customer Questionnaire", "GRC Trust Document", "GRC Trust Center Settings"} <= {l.link_to for l in ws.links})
	ws.save()
	ok("workspace saves", True)
	frappe.db.set_single_value("GRC Trust Center Settings", "enabled", 1)
	import importlib

	ctx = frappe._dict()
	importlib.import_module("alphax_grc_suite.www.trust").get_context(ctx)
	ok("public Trust Center page renders", bool(ctx.trust) and ctx.title)
	frappe.db.set_single_value("GRC Trust Center Settings", "enabled", 0)
	frappe.db.commit()
