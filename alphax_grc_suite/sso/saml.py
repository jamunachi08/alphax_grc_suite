# Copyright (c) 2026, Neotec Integrated Solutions
"""SAML 2.0 single sign-on (service provider, SP-initiated, HTTP-Redirect request and HTTP-POST response).

Checks on every response: XML signature against the identity provider's certificate (only the signed element is
trusted), issuer, audience, recipient and destination, time window with two minutes of clock skew, InResponseTo
matching a request this site issued in the last ten minutes, and one-time use of each assertion ID.

Endpoints
  /api/method/alphax_grc_suite.sso.saml.login      start sign-in (optional ?redirect_to=/app)
  /api/method/alphax_grc_suite.sso.saml.acs        assertion consumer service (identity provider posts here)
  /api/method/alphax_grc_suite.sso.saml.metadata   service provider metadata for the identity provider
"""

import base64
import datetime
import uuid
import zlib
from urllib.parse import quote, urlencode

import frappe
from frappe import _
from frappe.utils import cint, get_url

NS = {"samlp": "urn:oasis:names:tc:SAML:2.0:protocol", "saml": "urn:oasis:names:tc:SAML:2.0:assertion"}
SKEW = datetime.timedelta(minutes=2)


def settings():
	s = frappe.get_single("GRC Identity Settings")
	if not cint(s.saml_enabled):
		frappe.throw(_("SAML sign-in is not enabled."), frappe.PermissionError)
	return s


def sp_entity_id(s=None):
	s = s or frappe.get_single("GRC Identity Settings")
	return s.saml_sp_entity_id or get_url("/api/method/alphax_grc_suite.sso.saml.metadata")


def acs_url():
	return get_url("/api/method/alphax_grc_suite.sso.saml.acs")


def _now():
	return datetime.datetime.utcnow().replace(microsecond=0)


def _iso(dt):
	return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def _parse_time(v):
	return datetime.datetime.strptime(v.split(".")[0].rstrip("Z"), "%Y-%m-%dT%H:%M:%S")


def build_request(s):
	req_id = "_" + uuid.uuid4().hex
	xml = (f'<samlp:AuthnRequest xmlns:samlp="{NS["samlp"]}" xmlns:saml="{NS["saml"]}" ID="{req_id}" Version="2.0" '
		f'IssueInstant="{_iso(_now())}" Destination="{s.saml_idp_sso_url}" AssertionConsumerServiceURL="{acs_url()}" '
		f'ProtocolBinding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST"><saml:Issuer>{sp_entity_id(s)}</saml:Issuer>'
		f'<samlp:NameIDPolicy Format="urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress" AllowCreate="true"/></samlp:AuthnRequest>')
	deflated = zlib.compress(xml.encode())[2:-4]
	return req_id, base64.b64encode(deflated).decode()


@frappe.whitelist(allow_guest=True)
def login(redirect_to=None):
	s = settings()
	req_id, encoded = build_request(s)
	relay = redirect_to if (redirect_to or "").startswith("/") and not (redirect_to or "").startswith("//") else "/app"
	frappe.cache.set_value(f"axg_saml_req:{req_id}", relay, expires_in_sec=600)
	sep = "&" if "?" in s.saml_idp_sso_url else "?"
	frappe.local.response["type"] = "redirect"
	frappe.local.response["location"] = s.saml_idp_sso_url + sep + urlencode({"SAMLRequest": encoded, "RelayState": req_id})


def _cert(s):
	pem = (s.saml_idp_certificate or "").strip()
	if "BEGIN CERTIFICATE" not in pem:
		pem = "-----BEGIN CERTIFICATE-----\n" + pem + "\n-----END CERTIFICATE-----"
	return pem


def verify_response(saml_response_b64, s, now=None):
	"""Validate a SAMLResponse and return (email, attributes, in_response_to). Raises on any failed check."""
	from lxml import etree
	from signxml import XMLVerifier

	raw = base64.b64decode(saml_response_b64)
	root = etree.fromstring(raw, parser=etree.XMLParser(resolve_entities=False, no_network=True))
	status = root.find("samlp:Status/samlp:StatusCode", NS)
	if status is None or not status.get("Value", "").endswith(":Success"):
		raise ValueError(_("The identity provider did not report success."))
	dest = root.get("Destination")
	if dest and dest != acs_url():
		raise ValueError(_("The response was sent to a different address."))
	verified = XMLVerifier().verify(raw, x509_cert=_cert(s)).signed_xml  # only what the signature covers is used
	assertion = verified if verified.tag == f"{{{NS['saml']}}}Assertion" else verified.find("saml:Assertion", NS)
	if assertion is None:
		raise ValueError(_("No signed assertion in the response."))
	now = now or _now()
	issuer = assertion.findtext("saml:Issuer", namespaces=NS)
	if s.saml_idp_entity_id and issuer != s.saml_idp_entity_id:
		raise ValueError(_("Unexpected identity provider: {0}").format(issuer))
	cond = assertion.find("saml:Conditions", NS)
	if cond is not None:
		if cond.get("NotBefore") and now + SKEW < _parse_time(cond.get("NotBefore")):
			raise ValueError(_("The assertion is not valid yet."))
		if cond.get("NotOnOrAfter") and now - SKEW >= _parse_time(cond.get("NotOnOrAfter")):
			raise ValueError(_("The assertion has expired."))
		auds = [a.text for a in cond.findall("saml:AudienceRestriction/saml:Audience", NS)]
		if auds and sp_entity_id(s) not in auds:
			raise ValueError(_("The assertion is for a different service."))
	sc = assertion.find("saml:Subject/saml:SubjectConfirmation/saml:SubjectConfirmationData", NS)
	in_resp = sc.get("InResponseTo") if sc is not None else None
	if sc is not None:
		if sc.get("Recipient") and sc.get("Recipient") != acs_url():
			raise ValueError(_("The assertion names a different recipient."))
		if sc.get("NotOnOrAfter") and now - SKEW >= _parse_time(sc.get("NotOnOrAfter")):
			raise ValueError(_("The assertion has expired."))
	attrs = {}
	for a in assertion.findall("saml:AttributeStatement/saml:Attribute", NS):
		vals = [v.text for v in a.findall("saml:AttributeValue", NS)]
		attrs[a.get("Name")] = vals[0] if len(vals) == 1 else vals
	key = s.saml_email_attribute
	email = attrs.get(key) if key else None
	if not email:
		email = assertion.findtext("saml:Subject/saml:NameID", namespaces=NS)
	if not email or "@" not in str(email):
		raise ValueError(_("The assertion carries no email address."))
	aid = (assertion.get("ID") or "")[:140]
	if not aid:
		raise ValueError(_("The assertion has no ID."))
	try:  # one-time use, enforced by the database rather than a cache that could be unavailable
		frappe.get_doc({"doctype": "GRC SSO Assertion", "__newname": aid, "email": str(email)[:140], "used_on": frappe.utils.now_datetime()}).insert(
			ignore_permissions=True)
	except frappe.DuplicateEntryError:
		raise ValueError(_("This sign-in assertion was already used."))
	return str(email).strip().lower(), attrs, in_resp


@frappe.whitelist(allow_guest=True, methods=["POST"])
def acs(SAMLResponse=None, RelayState=None):
	s = settings()
	try:
		email, attrs, in_resp = verify_response(SAMLResponse or "", s)
		if not in_resp or in_resp != RelayState:
			raise ValueError(_("The response does not answer a sign-in started here."))
		relay = frappe.cache.get_value(f"axg_saml_req:{in_resp}", expires=True)
		if relay is None:
			raise ValueError(_("The sign-in request has expired. Start again."))
		frappe.cache.delete_value(f"axg_saml_req:{in_resp}")
		user = _ensure_user(email, attrs, s)
	except Exception as e:
		frappe.log_error(title="SAML sign-in rejected", message=str(e))
		frappe.respond_as_web_page(_("Sign-in failed"), _("Single sign-on was rejected: {0}").format(frappe.utils.escape_html(str(e))),
			http_status_code=401, indicator_color="red")
		return
	frappe.local.login_manager.login_as(user)
	frappe.local.response["type"] = "redirect"
	frappe.local.response["location"] = relay or "/app"


def _ensure_user(email, attrs, s):
	if frappe.db.exists("User", email):
		if not cint(frappe.db.get_value("User", email, "enabled")):
			raise ValueError(_("The user account is disabled."))
		return email
	if not cint(s.saml_allow_signup):
		raise ValueError(_("No user exists for {0}, and sign-up through single sign-on is off.").format(email))
	first = attrs.get("givenName") or attrs.get("http://schemas.xmlsoap.org/ws/2005/05/identity/claims/givenname") or email.split("@")[0]
	user = frappe.get_doc({"doctype": "User", "email": email, "first_name": first, "send_welcome_email": 0, "user_type": "System User",
		"roles": [{"role": r.strip()} for r in (s.saml_default_roles or "").splitlines() if r.strip() and frappe.db.exists("Role", r.strip())]})
	user.flags.ignore_permissions = True
	user.insert()
	return email


@frappe.whitelist(allow_guest=True)
def metadata():
	s = frappe.get_single("GRC Identity Settings")
	xml = (f'<?xml version="1.0"?><md:EntityDescriptor xmlns:md="urn:oasis:names:tc:SAML:2.0:metadata" entityID="{sp_entity_id(s)}">'
		f'<md:SPSSODescriptor AuthnRequestsSigned="false" WantAssertionsSigned="true" protocolSupportEnumeration="urn:oasis:names:tc:SAML:2.0:protocol">'
		f'<md:NameIDFormat>urn:oasis:names:tc:SAML:1.1:nameid-format:emailAddress</md:NameIDFormat>'
		f'<md:AssertionConsumerService Binding="urn:oasis:names:tc:SAML:2.0:bindings:HTTP-POST" Location="{acs_url()}" index="0" isDefault="true"/>'
		f'</md:SPSSODescriptor></md:EntityDescriptor>')
	frappe.local.response["type"] = "binary"
	frappe.local.response["filename"] = "alphax-grc-sp-metadata.xml"
	frappe.local.response["filecontent"] = xml.encode()
	frappe.local.response["content_type"] = "application/samlmetadata+xml"


def purge_assertions():
	"""Assertion IDs are kept two days, well past any assertion's validity window."""
	frappe.db.delete("GRC SSO Assertion", {"used_on": ["<", frappe.utils.add_days(frappe.utils.now_datetime(), -2)]})

