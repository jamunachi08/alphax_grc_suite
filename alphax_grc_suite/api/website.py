# Copyright (c) 2026, Neotec Integrated Solutions
"""Public product page (/alphax-grc): demo requests become ERPNext Leads."""

import re

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cstr, escape_html

INTERESTS = {"Internal audit", "Risk and controls", "Compliance and policies (NCA, SAMA, PDPL)", "Business continuity", "Whole suite"}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=60 * 60)
def request_demo(name, organisation, email, interest=None, message=None, website=None, lang=None):
	if lang in ("ar", "en"):
		frappe.local.lang = lang  # reply in the language the visitor chose on the page
	if website:  # honeypot: real visitors never fill this hidden field
		return {"ok": True}
	name, organisation, email = cstr(name).strip()[:140], cstr(organisation).strip()[:140], cstr(email).strip()[:140]
	if not name or not organisation or not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
		frappe.throw(_("Please add your name, organisation and a valid work email."))
	interest = interest if interest in INTERESTS else "Whole suite"
	message = cstr(message).strip()[:2000]
	note = (f"<p><b>Demo request from the AlphaX GRC website</b></p><p>Interest: {escape_html(interest)}</p>"
		f"<p>Page language: {'Arabic' if lang == 'ar' else 'English'}</p><p>{escape_html(message)}</p>")
	if frappe.db.exists("DocType", "Lead"):
		existing = frappe.db.get_value("Lead", {"email_id": email})
		lead = frappe.get_doc("Lead", existing) if existing else frappe.get_doc({"doctype": "Lead", "first_name": name,
			"company_name": organisation, "email_id": email, "status": "Lead", "request_type": "Product Enquiry"})
		if not existing and lang == "ar" and lead.meta.has_field("language") and frappe.db.exists("Language", "ar"):
			lead.language = "ar"
		if frappe.db.exists("Lead Source", "Website"):
			lead.source = lead.source or "Website"
		lead.flags.ignore_permissions = True
		lead.flags.ignore_mandatory = True
		lead.save() if existing else lead.insert()
		lead.add_comment("Comment", note)
		ref = ("Lead", lead.name)
	else:
		frappe.log_error(title="AlphaX GRC demo request", message=f"{name} | {organisation} | {email} | {interest} | {message}")
		ref = (None, None)
	for u in frappe.get_all("Has Role", filters={"role": "GRC Manager", "parenttype": "User"}, pluck="parent", distinct=True):
		if u in ("Administrator", "Guest"):
			continue
		frappe.get_doc({"doctype": "Notification Log", "for_user": u, "type": "Alert", "document_type": ref[0], "document_name": ref[1],
			"subject": _("Demo request: {0} from {1} ({2})").format(name, organisation, interest)}).insert(ignore_permissions=True)
	return {"ok": True}
