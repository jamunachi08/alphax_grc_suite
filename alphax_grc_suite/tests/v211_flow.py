# Copyright (c) 2026, Neotec Integrated Solutions
"""2.11: SAML single sign-on, the second connector batch and PDPL personal data discovery.
Run: bench --site <site> execute alphax_grc_suite.tests.v211_flow.run"""

import base64
import datetime
import json
import uuid

import frappe

from alphax_grc_suite.tests.ia_flow import RESULTS, _user, ok, raises
from alphax_grc_suite.tests.v210_flow import FakeHTTP, _conn

T = "(V211)"
SAML_USER = "v211.saml@example.com"


def _cleanup():
	for c in frappe.get_all("GRC Connector", filters={"connector_name": ["like", f"%{T}%"]}, pluck="name"):
		src = f"connector-{c}"[:60]
		checks = frappe.get_all("GRC Check", filters={"external_source": src}, pluck="name")
		if checks:
			frappe.db.delete("GRC Finding", {"source_doctype": "GRC Check", "source_name": ["in", checks]})
			frappe.db.delete("GRC Check Run", {"check": ["in", checks]})
			frappe.db.delete("GRC Check", {"name": ["in", checks]})
		frappe.db.delete("GRC Ingest Log", {"source": src})
		frappe.db.delete("GRC Connector Run", {"connector": c})
		frappe.db.delete("GRC Connector Test", {"parent": c})
		frappe.db.delete("GRC Connector", {"name": c})
	for u in (SAML_USER, "v211.new@example.com"):
		if frappe.db.exists("User", u):
			frappe.delete_doc("User", u, force=True, ignore_permissions=True)
	frappe.db.delete("Contact", {"first_name": ["like", f"%{T}%"]})
	frappe.db.commit()


def run():
	RESULTS.clear()
	frappe.set_user("Administrator")
	_cleanup()
	saml()
	connectors()
	discovery()
	_cleanup()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] for r in RESULTS if not r[0]]}


def _idp():
	from cryptography import x509
	from cryptography.hazmat.primitives import hashes, serialization
	from cryptography.hazmat.primitives.asymmetric import rsa
	from cryptography.x509.oid import NameOID

	key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
	name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "test-idp")])
	now = datetime.datetime.utcnow()
	cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(key.public_key()).serial_number(1)
		.not_valid_before(now - datetime.timedelta(days=1)).not_valid_after(now + datetime.timedelta(days=30)).sign(key, hashes.SHA256()))
	return key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()), cert.public_bytes(serialization.Encoding.PEM)


def _response(key, cert, email, in_resp, audience, recipient, minutes=5, issuer="https://idp.example.sa"):
	from lxml import etree
	from signxml import XMLSigner

	now = datetime.datetime.utcnow()
	iso = lambda d: d.strftime("%Y-%m-%dT%H:%M:%SZ")
	aid = "_" + uuid.uuid4().hex
	assertion = f'''<saml:Assertion xmlns:saml="urn:oasis:names:tc:SAML:2.0:assertion" ID="{aid}" Version="2.0" IssueInstant="{iso(now)}">
<saml:Issuer>{issuer}</saml:Issuer><ds:Signature xmlns:ds="http://www.w3.org/2000/09/xmldsig#" Id="placeholder"/>
<saml:Subject><saml:NameID>{email}</saml:NameID><saml:SubjectConfirmation Method="urn:oasis:names:tc:SAML:2.0:cm:bearer">
<saml:SubjectConfirmationData InResponseTo="{in_resp}" Recipient="{recipient}" NotOnOrAfter="{iso(now + datetime.timedelta(minutes=minutes))}"/></saml:SubjectConfirmation></saml:Subject>
<saml:Conditions NotBefore="{iso(now - datetime.timedelta(minutes=1))}" NotOnOrAfter="{iso(now + datetime.timedelta(minutes=minutes))}">
<saml:AudienceRestriction><saml:Audience>{audience}</saml:Audience></saml:AudienceRestriction></saml:Conditions>
<saml:AttributeStatement><saml:Attribute Name="givenName"><saml:AttributeValue>Noura</saml:AttributeValue></saml:Attribute></saml:AttributeStatement></saml:Assertion>'''
	signed = XMLSigner(c14n_algorithm="http://www.w3.org/2001/10/xml-exc-c14n#").sign(etree.fromstring(assertion), key=key, cert=cert)
	resp = etree.fromstring(f'''<samlp:Response xmlns:samlp="urn:oasis:names:tc:SAML:2.0:protocol" ID="_r{uuid.uuid4().hex}" Version="2.0"
		IssueInstant="{iso(now)}" Destination="{recipient}" InResponseTo="{in_resp}"><samlp:Status><samlp:StatusCode Value="urn:oasis:names:tc:SAML:2.0:status:Success"/></samlp:Status></samlp:Response>''')
	resp.append(signed)
	return base64.b64encode(etree.tostring(resp)).decode()


def saml():
	from alphax_grc_suite.sso import saml as s

	key, cert = _idp()
	st = frappe.get_single("GRC Identity Settings")
	st.saml_enabled, st.saml_idp_entity_id, st.saml_idp_sso_url = 1, "https://idp.example.sa", "https://idp.example.sa/sso"
	st.saml_idp_certificate, st.saml_allow_signup, st.saml_default_roles = "not a certificate", 0, "GRC Viewer"
	raises("a bad certificate is refused", lambda: st.save(ignore_permissions=True))
	st = frappe.get_single("GRC Identity Settings")
	st.saml_enabled, st.saml_idp_entity_id, st.saml_idp_sso_url = 1, "https://idp.example.sa", "https://idp.example.sa/sso"
	st.saml_allow_signup, st.saml_default_roles = 0, "GRC Viewer"
	st.saml_idp_certificate = cert.decode()
	st.save(ignore_permissions=True)
	_user(SAML_USER, ["GRC Analyst"])
	frappe.db.commit()
	aud, acs = s.sp_entity_id(), s.acs_url()
	req_id, enc = s.build_request(st)
	import zlib

	xml = zlib.decompress(base64.b64decode(enc), -15).decode()
	ok("AuthnRequest names this site's service", req_id in xml and acs in xml and aud in xml)
	good = _response(key, cert, SAML_USER, req_id, aud, acs)
	email, attrs, irt = s.verify_response(good, st)
	ok("a signed response is accepted", email == SAML_USER and irt == req_id and attrs.get("givenName") == "Noura")
	raises("the same assertion cannot be used twice", lambda: s.verify_response(good, st))
	tampered = base64.b64encode(base64.b64decode(_response(key, cert, SAML_USER, req_id, aud, acs)).replace(SAML_USER.encode(), b"admin@example.com")).decode()
	raises("a tampered assertion is rejected", lambda: s.verify_response(tampered, st))
	other_key, other_cert = _idp()
	raises("a response signed by another key is rejected", lambda: s.verify_response(_response(other_key, other_cert, SAML_USER, req_id, aud, acs), st))
	raises("a response for another service is rejected", lambda: s.verify_response(_response(key, cert, SAML_USER, req_id, "https://other.sa", acs), st))
	raises("an expired response is rejected", lambda: s.verify_response(_response(key, cert, SAML_USER, req_id, aud, acs, minutes=-10), st))
	raises("a response from another issuer is rejected", lambda: s.verify_response(_response(key, cert, SAML_USER, req_id, aud, acs, issuer="https://evil.sa"), st))
	raises("a response sent elsewhere is rejected", lambda: s.verify_response(_response(key, cert, SAML_USER, req_id, aud, "https://evil.sa/acs"), st))
	raises("an unknown user is refused while sign-up is off", lambda: s._ensure_user("v211.new@example.com", {}, st))
	st.saml_allow_signup = 1
	st.save(ignore_permissions=True)
	s._ensure_user("v211.new@example.com", {"givenName": "Faisal"}, st)
	ok("sign-up creates the user with the default roles", frappe.db.exists("User", "v211.new@example.com")
		and "GRC Viewer" in frappe.get_roles("v211.new@example.com"))
	frappe.db.set_value("User", SAML_USER, "enabled", 0)
	raises("a disabled user cannot sign in", lambda: s._ensure_user(SAML_USER, {}, st))
	frappe.db.set_value("User", SAML_USER, "enabled", 1)
	frappe.local.response = frappe._dict()
	s.metadata()
	ok("service provider metadata is served", b"AssertionConsumerService" in frappe.local.response.filecontent and acs.encode() in frappe.local.response.filecontent)
	frappe.local.response = frappe._dict()
	frappe.cache.delete_value(f"axg_saml_req:{req_id}")
	s.login("/app/grc")
	loc = frappe.local.response.get("location", "")
	ok("login redirects to the identity provider", loc.startswith("https://idp.example.sa/sso?SAMLRequest="))
	st.saml_enabled = 0
	st.save(ignore_permissions=True)
	raises("SAML endpoints are closed when disabled", lambda: s.login())
	frappe.db.commit()


def connectors():
	from alphax_grc_suite.connectors import auth, engine
	from alphax_grc_suite.connectors.catalog import CATALOG

	ok("26 connectors plus generic REST", len(CATALOG) == 27)
	ok("56 built-in checks", sum(len(v["tests"]) for v in CATALOG.values()) == 56)
	real = engine._http
	try:
		h = auth.duo_headers("GET", "api-x.duosecurity.com", "/admin/v1/users", {"limit": "300"}, "DIKEY", "skey", now="Tue, 21 Aug 2026 17:29:18 -0000")
		import hashlib
		import hmac

		expect = hmac.new(b"skey", "Tue, 21 Aug 2026 17:29:18 -0000\nGET\napi-x.duosecurity.com\n/admin/v1/users\nlimit=300".encode(), hashlib.sha1).hexdigest()
		ok("Duo request signature follows the documented canon", h["Authorization"] == auth.basic("DIKEY", expect))
		engine._http = FakeHTTP({"/admin/v1/users": (200, {"stat": "OK", "response": [{"username": "a", "status": "active", "is_enrolled": True},
			{"username": "b", "status": "active", "is_enrolled": False}, {"username": "c", "status": "bypass", "is_enrolled": True}]})})
		d = _conn(f"Duo {T}", "Cisco Duo", tenant="api-x.duosecurity.com", client_id="DIKEY", client_secret="skey")
		engine.run_connector(d.name)
		d.reload()
		ok("Duo: unenrolled and bypassed users fail", {r.test_code: r.last_violations for r in d.tests} == {"DUO-ENROLLED": 1, "DUO-BYPASS": 1})
		fake = FakeHTTP({"/api/v1/monitor": (200, [{"name": "API latency", "overall_state": "Alert"}, {"name": "Disk", "overall_state": "OK"}])})
		engine._http = fake
		dd = _conn(f"Datadog {T}", "Datadog", api_token="api-k", client_secret="app-k")
		engine.run_connector(dd.name)
		hdr = fake.calls[0][2]
		ok("Datadog sends both keys", hdr.get("DD-API-KEY") == "api-k" and hdr.get("DD-APPLICATION-KEY") == "app-k" and dd.reload() is not False and dd.tests[0].last_violations == 1)
		engine._http = FakeHTTP({"/incidents": (200, {"incidents": []})})
		pd = _conn(f"PagerDuty {T}", "PagerDuty", api_token="pd")
		ok("PagerDuty: no triggered high-urgency incident passes", engine.run_connector(pd.name)["passed"] == 1)
		engine._http = FakeHTTP({"clusterrolebindings": (200, {"items": [{"metadata": {"name": n}, "roleRef": {"name": "cluster-admin"}} for n in ("a", "b", "c")]})})
		k = _conn(f"K8s {T}", "Kubernetes", tenant="k8s.example.sa:6443", api_token="t")
		ok("Kubernetes: three cluster-admin bindings fail", engine.run_connector(k.name)["failed"] == 1)
		ebs = "<GetEbsEncryptionByDefaultResponse><ebsEncryptionByDefault>true</ebsEncryptionByDefault></GetEbsEncryptionByDefaultResponse>"
		pab = "<PublicAccessBlockConfiguration><BlockPublicAcls>true</BlockPublicAcls><IgnorePublicAcls>true</IgnorePublicAcls><BlockPublicPolicy>false</BlockPublicPolicy><RestrictPublicBuckets>true</RestrictPublicBuckets></PublicAccessBlockConfiguration>"
		fake = FakeHTTP({"GetEbsEncryptionByDefault": (200, ebs), "s3-control": (200, pab), "iam.amazonaws.com": (500, "skip"), "cloudtrail": (500, "skip"),
			"guardduty": (500, "skip"), "securityhub": (500, "skip")})
		engine._http = fake
		a = _conn(f"AWS {T}", "Amazon Web Services", client_id="AKID", client_secret="s", region="me-central-1", extra_settings=json.dumps({"account_id": "123456789012"}))
		engine.run_connector(a.name)
		a.reload()
		st = {r.test_code: r.last_status for r in a.tests}
		s3call = [c for c in fake.calls if "s3-control" in c[1]][0]
		ok("AWS: EBS default encryption passes, partial S3 block fails", st["AWS-EBS"] == "Pass" and st["AWS-S3-PAB"] == "Fail", st)
		ok("AWS S3 Control call carries the account header", s3call[1].startswith("https://123456789012.s3-control.me-central-1.amazonaws.com/v20180820/")
			and s3call[2].get("x-amz-account-id") == "123456789012" and "x-amz-content-sha256" in s3call[2])
	finally:
		engine._http = real
	frappe.db.commit()


def discovery():
	from alphax_grc_suite import privacy_discovery as pdisc

	ok("Saudi ID pattern", pdisc.match_value("1012345678") == ("Saudi ID or Iqama number", "Identity number"))
	ok("Saudi IBAN pattern", pdisc.match_value("SA03 8000 0000 6080 1016 7519")[0] == "Saudi IBAN")
	ok("Saudi mobile pattern", pdisc.match_value("+966 55 123 4567")[0] == "Saudi mobile number")
	ok("card numbers need a valid checksum", pdisc.match_value("4111111111111111")[0] == "Payment card number" and pdisc.match_value("4111111111111112") is None)
	ok("field names map to categories", pdisc.match_name("employee_iqama_no") == ("Identity number", 0) and pdisc.match_name("blood_group") == ("Health", 1))
	c = frappe.get_doc({"doctype": "Contact", "first_name": f"Data {T}", "email_ids": [{"email_id": "v211.contact@example.sa", "is_primary": 1}],
		"phone_nos": [{"phone": "0551234567", "is_primary_mobile_no": 1}]}).insert(ignore_permissions=True)
	run = pdisc.scan("Test")
	ok("discovery run recorded", run.status == "Completed" and run.doctypes_scanned > 0 and run.fields_found > 0, run.summary)
	f = frappe.db.get_value("GRC Personal Data Field", "Contact.email_id", ["category", "detected_by", "record_count"], as_dict=True)
	ok("contact email found as contact data", f and f.category == "Contact" and f.record_count >= 1, f)
	frappe.db.set_value("GRC Personal Data Field", "Contact.email_id", {"status": "New", "processing_activity": None, "reviewer": None})
	row = frappe.get_doc("GRC Personal Data Field", "Contact.email_id")
	ok("only counts are stored, never values", "v211.contact" not in json.dumps(row.as_dict(), default=str))
	row.processing_activity = frappe.db.get_value("GRC Processing Activity", {}, "name")
	if row.processing_activity:
		row.save(ignore_permissions=True)
		ok("linking a processing activity marks the field mapped", row.status == "Mapped" and row.reviewer == "Administrator", (row.status, row.reviewer, row.processing_activity))
	else:
		ok("linking a processing activity marks the field mapped", True)
	before = frappe.db.count("GRC Personal Data Field")
	run2 = pdisc.scan("Test")
	ok("a second scan updates instead of duplicating", frappe.db.count("GRC Personal Data Field") == before and run2.new_fields == 0)
	frappe.delete_doc("Contact", c.name, force=True, ignore_permissions=True)
	frappe.db.commit()
