# Copyright (c) 2026, Neotec Integrated Solutions
"""Identity security for GRC users: enforced two-factor sign-in for GRC roles and single sign-on with Microsoft
Entra ID, Okta or Google through Frappe's own login providers."""

import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, now_datetime

DEFAULT_ROLES = ["GRC Manager", "GRC Analyst", "GRC Compliance Head", "Chief Audit Executive", "Audit Manager", "Internal Auditor",
	"Data Protection Officer", "GRC Board Secretary", "System Manager"]


def provider_values(provider, tenant):
	if provider == "Microsoft Entra ID":
		root = f"https://login.microsoftonline.com/{tenant}/oauth2/v2.0"
		return {"provider_name": "Microsoft Entra ID", "social_login_provider": "Custom", "custom_base_url": 1,
			"base_url": "https://graph.microsoft.com", "authorize_url": f"{root}/authorize", "access_token_url": f"{root}/token",
			"redirect_url": "/api/method/frappe.integrations.oauth2_logins.custom/microsoft_entra_id", "api_endpoint": "oidc/userinfo",
			"auth_url_data": json.dumps({"response_type": "code", "scope": "openid email profile"}), "user_id_property": "sub", "icon": "fa fa-windows"}
	if provider == "Okta":
		root = f"https://{tenant}/oauth2/default/v1"
		return {"provider_name": "Okta", "social_login_provider": "Custom", "custom_base_url": 1, "base_url": f"https://{tenant}",
			"authorize_url": f"{root}/authorize", "access_token_url": f"{root}/token",
			"redirect_url": "/api/method/frappe.integrations.oauth2_logins.custom/okta", "api_endpoint": "oauth2/default/v1/userinfo",
			"auth_url_data": json.dumps({"response_type": "code", "scope": "openid email profile"}), "user_id_property": "sub"}
	if provider == "Google":
		return {"provider_name": "Google", "social_login_provider": "Google"}
	frappe.throw(_("Choose an identity provider."))


class GRCIdentitySettings(Document):
	def onload(self):
		self.set_onload("status", status())
		if self.sso_provider:
			key = frappe.scrub(self.sso_provider) if self.sso_provider != "Google" else "google"
			path = provider_values(self.sso_provider, self.sso_tenant or "<tenant>").get("redirect_url") or \
				"/api/method/frappe.integrations.oauth2_logins.login_via_google"
			self.set_onload("redirect_url", frappe.utils.get_url(path))
			self.set_onload("provider_key", key)

	def validate(self):
		if not (self.mfa_roles or "").strip():
			self.mfa_roles = "\n".join(DEFAULT_ROLES)
		if cint(self.saml_enabled):
			if not (self.saml_idp_sso_url or "").startswith("https://"):
				frappe.throw(_("The identity provider sign-in URL must use HTTPS."))
			if not (self.saml_idp_certificate or "").strip():
				frappe.throw(_("Paste the identity provider's signing certificate."))
			from cryptography import x509

			from alphax_grc_suite.sso.saml import _cert

			try:
				x509.load_pem_x509_certificate(_cert(self).encode())
			except Exception:
				frappe.throw(_("The signing certificate could not be read."))
		if self.sso_provider in ("Microsoft Entra ID", "Okta") and not self.sso_tenant:
			frappe.throw(_("Enter the tenant ID or domain for {0}.").format(self.sso_provider))

	def roles(self):
		return [r.strip() for r in (self.mfa_roles or "").splitlines() if r.strip() and frappe.db.exists("Role", r.strip())]

	@frappe.whitelist()
	def apply(self):
		frappe.only_for(("System Manager", "GRC Manager"))
		self.save()
		out = []
		if cint(self.enforce_mfa):
			frappe.db.set_single_value("System Settings", {"enable_two_factor_auth": 1, "two_factor_method": self.mfa_method or "OTP App"})
			frappe.clear_cache()
			roles = self.roles()
			for r in roles:
				frappe.db.set_value("Role", r, "two_factor_auth", 1)
			out.append(_("Two-factor sign-in required for {0} roles ({1}).").format(len(roles), self.mfa_method or "OTP App"))
		if self.sso_provider and self.sso_client_id:
			secret = self.get_password("sso_client_secret", raise_exception=False)
			if not secret:
				frappe.throw(_("Enter the client secret."))
			vals = provider_values(self.sso_provider, self.sso_tenant)
			name = frappe.scrub(vals["provider_name"])
			doc = frappe.get_doc("Social Login Key", name) if frappe.db.exists("Social Login Key", name) else frappe.new_doc("Social Login Key")
			if doc.is_new() and vals.get("social_login_provider") != "Custom":
				doc.social_login_provider = vals["social_login_provider"]
				doc.get_social_login_provider(vals["social_login_provider"], initialize=True) if hasattr(doc, "get_social_login_provider") else None
			doc.update(vals)
			doc.update({"enable_social_login": 1, "client_id": self.sso_client_id, "client_secret": secret,
				"sign_ups": "Allow" if cint(self.sso_allow_signup) else "Deny"})
			if vals.get("social_login_provider") == "Google":
				doc.update({"base_url": "https://www.googleapis.com", "authorize_url": "https://accounts.google.com/o/oauth2/auth",
					"access_token_url": "https://accounts.google.com/o/oauth2/token", "api_endpoint": "oauth2/v2/userinfo",
					"redirect_url": "/api/method/frappe.integrations.oauth2_logins.login_via_google",
					"auth_url_data": json.dumps({"scope": "https://www.googleapis.com/auth/userinfo.profile https://www.googleapis.com/auth/userinfo.email", "response_type": "code"})})
			doc.flags.ignore_permissions = True
			doc.save()
			self.db_set("sso_social_login_key", doc.name)
			out.append(_("Single sign-on with {0} is on. Register this redirect URL with the provider: {1}").format(
				self.sso_provider, frappe.utils.get_url(doc.redirect_url)))
		self.db_set({"last_applied": now_datetime(), "last_result": "\n".join(out) or _("Nothing to apply.")})
		return status()


def status():
	"""Users with GRC roles and whether they can sign in with two-factor."""
	s = frappe.get_single("GRC Identity Settings") if frappe.db.exists("DocType", "GRC Identity Settings") else None
	roles = s.roles() if s else DEFAULT_ROLES
	users = frappe.get_all("Has Role", filters={"role": ["in", roles], "parenttype": "User"}, pluck="parent", distinct=True)
	users = [u for u in users if u not in ("Administrator", "Guest") and frappe.db.get_value("User", u, "enabled")]
	enabled = cint(frappe.db.get_single_value("System Settings", "enable_two_factor_auth"))
	roles_on = [r for r in roles if cint(frappe.db.get_value("Role", r, "two_factor_auth"))]
	sso = frappe.get_all("Social Login Key", filters={"enable_social_login": 1}, pluck="provider_name")
	return {"two_factor_enabled": enabled, "roles": roles, "roles_enforced": roles_on, "grc_users": len(users),
		"sso_providers": sso + (["SAML"] if s and cint(s.saml_enabled) else []), "covered": enabled and len(roles_on) == len(roles)}
