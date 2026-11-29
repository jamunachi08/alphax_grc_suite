"""Public Trust Center API (guest-accessible endpoints are rate limited and validated)."""

import re

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, get_datetime, getdate, now_datetime

FREE_DOMAINS = {"gmail.com", "googlemail.com", "hotmail.com", "outlook.com", "live.com", "yahoo.com", "icloud.com",
	"aol.com", "proton.me", "protonmail.com", "gmx.com", "mail.com", "yandex.com", "zoho.com"}
EMAIL_RE = re.compile(r"^[^@\s]+@([A-Za-z0-9-]+\.)+[A-Za-z]{2,}$")


def settings():
	return frappe.get_cached_doc("GRC Trust Center Settings")


def public_context(lang="en"):
	"""Everything the public page shows. Only data explicitly marked public is returned."""
	s = settings()
	ar = lang == "ar"
	out = {
		"lang": "ar" if ar else "en", "dir": "rtl" if ar else "ltr",
		"title": (s.page_title_ar if ar else s.page_title) or "Security & Trust Center",
		"intro": (s.intro_ar if ar else s.intro) or "", "security_email": s.security_email,
		"nda_text": s.nda_text or "",
		"certifications": frappe.get_all("GRC Certification", filters={"show_on_trust_center": 1, "status": ("in", ("Active", "In Progress"))},
			fields=["name", "certification_name", "certification_name_ar", "issuer", "status", "expires_on", "scope", "certificate_access"],
			order_by="status asc, certification_name asc", ignore_permissions=True),
		"documents": frappe.get_all("GRC Trust Document", filters={"published": 1}, fields=["name", "title", "title_ar", "category",
			"access_level", "description", "valid_until"], order_by="category asc, title asc", ignore_permissions=True),
	}
	out["documents"] = [d for d in out["documents"] if not d.valid_until or getdate(d.valid_until) >= getdate()]
	if cint(s.show_policies):
		out["policies"] = frappe.get_all("GRC Policy", filters={"status": "Published", "publish_on_trust_center": 1},
			fields=["title", "title_ar", "trust_summary", "trust_summary_ar", "effective_date", "version"], order_by="title asc",
			ignore_permissions=True)
	if cint(s.show_subprocessors):
		out["subprocessors"] = frappe.get_all("GRC Third Party", filters={"public_subprocessor": 1, "status": ("in", ("Active", "Onboarding"))},
			fields=["party_name", "subprocessor_purpose", "country", "hosting_location"], order_by="party_name asc", ignore_permissions=True)
	if cint(s.show_readiness):
		from alphax_grc_suite.api.cockpit import readiness_all

		out["readiness"] = [{"title": r.get("title") or r["framework"], "score": r["score"]} for r in readiness_all() if r["score"] > 0]
	if cint(s.show_controls):
		rows = frappe.db.sql("""select domain, count(*) total, sum(status in ('Implemented','Operating')) live
			from `tabGRC Control` where status!='Retired' and ifnull(domain,'')!='' group by domain order by domain""", as_dict=True)
		out["control_areas"] = [{"domain": r.domain, "live": cint(r.live), "total": cint(r.total)} for r in rows]
	return out


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=5, seconds=3600)
def request_access(requester_name, email, company, reason=None, job_title=None, nda_accepted=0):
	s = settings()
	if not cint(s.enabled):
		frappe.throw(_("The Trust Center is not available."), frappe.PermissionError)
	email = (email or "").strip().lower()
	if not EMAIL_RE.match(email):
		frappe.throw(_("Enter a valid business email address."))
	domain = email.split("@", 1)[1]
	if cint(s.block_free_email) and domain in FREE_DOMAINS:
		frappe.throw(_("Please use your company email address."))
	if not cint(nda_accepted):
		frappe.throw(_("You must accept the NDA terms to request access."))
	for v in (requester_name, company):
		if not (v or "").strip() or len(v) > 140:
			frappe.throw(_("Name and company are required."))
	if frappe.db.exists("GRC Trust Access Request", {"email": email, "status": "Pending"}):
		return {"status": "pending", "message": _("We already have a pending request from this address.")}
	doc = frappe.get_doc({
		"doctype": "GRC Trust Access Request", "requester_name": requester_name.strip()[:140], "email": email,
		"company": company.strip()[:140], "job_title": (job_title or "")[:140], "reason": (reason or "")[:2000],
		"nda_accepted": 1, "nda_accepted_on": now_datetime(), "request_ip": getattr(frappe.local, "request_ip", None), "status": "Pending",
	}).insert(ignore_permissions=True)
	auto = {d.strip().lower() for d in (s.auto_approve_domains or "").splitlines() if d.strip()}
	if domain in auto:
		from alphax_grc_suite.grc_trust.doctype.grc_trust_access_request.grc_trust_access_request import grant

		grant(doc, "Administrator")
		return {"status": "approved", "message": _("Approved. A private download link has been emailed to you.")}
	_notify_team(doc)
	return {"status": "pending", "message": _("Thank you. We will review your request and email you a private link.")}


def _notify_team(doc):
	recipients = frappe.db.sql_list("""select distinct u.name from `tabUser` u join `tabHas Role` r on r.parent=u.name
		where r.role in ('Trust Center Manager','GRC Manager') and u.enabled=1 and u.name not in ('Administrator','Guest')""")
	if recipients:
		try:
			frappe.sendmail(recipients=recipients, subject=_("Trust Center access request from {0}").format(doc.company),
				message=_("{0} ({1}) from {2} requested access. <a href='{3}'>Review</a>").format(
					frappe.utils.escape_html(doc.requester_name), doc.email, frappe.utils.escape_html(doc.company),
					frappe.utils.get_url_to_form(doc.doctype, doc.name)))
		except Exception:
			frappe.log_error(title="Trust request notification failed")


def _valid_request(token):
	if not token or len(token) < 20:
		return None
	name = frappe.db.get_value("GRC Trust Access Request", {"access_token": token, "status": "Approved"})
	if not name:
		return None
	doc = frappe.get_doc("GRC Trust Access Request", name)
	if doc.expires_on and get_datetime(doc.expires_on) < now_datetime():
		doc.db_set({"status": "Expired", "access_token": None})
		return None
	return doc


def granted_documents(req):
	granted = [d.document for d in req.documents]
	filters = {"published": 1, "access_level": "NDA"}
	if granted:
		filters["name"] = ("in", granted)
	docs = frappe.get_all("GRC Trust Document", filters=filters, fields=["name", "title", "title_ar", "category", "valid_until"],
		ignore_permissions=True)
	return [d for d in docs if not d.valid_until or getdate(d.valid_until) >= getdate()]


def access_context(token):
	req = _valid_request(token)
	if not req:
		return None
	return {"requester": req.requester_name, "company": req.company, "expires_on": req.expires_on,
		"remaining": max(0, cint(req.max_downloads) - cint(req.downloads_used)), "documents": granted_documents(req)}


def _send_file(file_url, filename):
	fname = frappe.db.get_value("File", {"file_url": file_url}, "name")
	if not fname:
		frappe.throw(_("File not found."), frappe.DoesNotExistError)
	content = frappe.get_doc("File", fname).get_content()
	frappe.local.response.filename = filename
	frappe.local.response.filecontent = content
	frappe.local.response.type = "download"


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=60, seconds=3600)
def download(token, document):
	req = _valid_request(token)
	if not req:
		frappe.throw(_("This link is invalid or has expired."), frappe.PermissionError)
	if cint(req.downloads_used) >= cint(req.max_downloads):
		frappe.throw(_("The download limit for this link has been reached."), frappe.PermissionError)
	if document not in {d.name for d in granted_documents(req)}:
		frappe.throw(_("This document is not part of your access."), frappe.PermissionError)
	file_url, title = frappe.db.get_value("GRC Trust Document", document, ["file", "title"])
	req.append("downloads", {"document": document, "downloaded_on": now_datetime(), "ip_address": getattr(frappe.local, "request_ip", None)})
	req.downloads_used = cint(req.downloads_used) + 1
	req.flags.ignore_permissions = True
	req.save()
	frappe.db.set_value("GRC Trust Document", document, "download_count",
		cint(frappe.db.get_value("GRC Trust Document", document, "download_count")) + 1, update_modified=False)
	frappe.db.commit()
	ext = file_url.rsplit(".", 1)[-1] if "." in file_url else "pdf"
	_send_file(file_url, f"{re.sub(r'[^A-Za-z0-9_-]+', '_', title)[:60]}.{ext}")


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=120, seconds=3600)
def public_download(document):
	d = frappe.db.get_value("GRC Trust Document", document, ["file", "title", "access_level", "published"], as_dict=True)
	if not d or not d.published or d.access_level != "Public" or not cint(settings().enabled):
		frappe.throw(_("Not available."), frappe.PermissionError)
	frappe.db.set_value("GRC Trust Document", document, "download_count",
		cint(frappe.db.get_value("GRC Trust Document", document, "download_count")) + 1, update_modified=False)
	ext = d.file.rsplit(".", 1)[-1] if "." in d.file else "pdf"
	_send_file(d.file, f"{re.sub(r'[^A-Za-z0-9_-]+', '_', d.title)[:60]}.{ext}")
