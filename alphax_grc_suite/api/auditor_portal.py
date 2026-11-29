"""External auditor portal: auditors see only engagements they were granted, until access expires."""

import frappe
from frappe import _
from frappe.utils import cint, getdate, now_datetime


def _access(engagement=None):
	user = frappe.session.user
	if user == "Guest":
		raise frappe.PermissionError
	filters = {"auditor": user, "active": 1, "expires_on": (">=", getdate())}
	if engagement:
		filters["engagement"] = engagement
	rows = frappe.get_all("GRC Auditor Access", filters=filters, fields=["name", "engagement", "can_raise_requests",
		"can_accept_evidence", "audit_firm", "expires_on"], ignore_permissions=True)
	if engagement and not rows:
		frappe.throw(_("You do not have access to this engagement."), frappe.PermissionError)
	return rows


def _touch(access_name, field="access_count"):
	cur = cint(frappe.db.get_value("GRC Auditor Access", access_name, field))
	frappe.db.set_value("GRC Auditor Access", access_name, {field: cur + 1, "last_access": now_datetime()}, update_modified=False)


def _request(name):
	req = frappe.db.get_value("GRC Evidence Request", name, ["name", "engagement"], as_dict=True)
	if not req or not req.engagement:
		frappe.throw(_("Not found."), frappe.PermissionError)
	return req, _access(req.engagement)[0]


@frappe.whitelist()
def my_engagements():
	out = []
	for a in _access():
		e = frappe.db.get_value("GRC Audit Engagement", a.engagement, ["name", "title", "status", "framework", "start_date",
			"end_date"], as_dict=True)
		e.update({"expires_on": a.expires_on, "firm": a.audit_firm})
		e["open_requests"] = frappe.db.count("GRC Evidence Request", {"engagement": a.engagement, "status": "Open"})
		e["submitted"] = frappe.db.count("GRC Evidence Request", {"engagement": a.engagement, "status": "Submitted"})
		out.append(e)
		_touch(a.name)
	return out


@frappe.whitelist()
def requests(engagement):
	a = _access(engagement)[0]
	rows = frappe.get_all("GRC Evidence Request", filters={"engagement": engagement, "status": ("!=", "Cancelled")},
		fields=["name", "title", "status", "due_date", "is_overdue", "control", "requirement", "instructions", "evidence",
			"auditor_feedback", "raised_by_auditor"], order_by="due_date asc", ignore_permissions=True)
	for r in rows:
		if r.evidence:
			r.evidence_title, r.has_file = frappe.db.get_value("GRC Evidence", r.evidence, ["title", "attachment"]) or ("", None)
			r.has_file = bool(r.has_file)
	return {"requests": rows, "can_raise": cint(a.can_raise_requests), "can_accept": cint(a.can_accept_evidence)}


@frappe.whitelist()
def download_evidence(request):
	req, a = _request(request)
	ev = frappe.db.get_value("GRC Evidence Request", req.name, "evidence")
	file_url = ev and frappe.db.get_value("GRC Evidence", ev, "attachment")
	if not file_url:
		frappe.throw(_("No file has been provided for this request yet."))
	_touch(a.name, "downloads")
	frappe.get_doc("GRC Evidence Request", req.name).add_comment("Info", _("Evidence downloaded by auditor {0}").format(frappe.session.user))
	fname = frappe.db.get_value("File", {"file_url": file_url}, "name")
	f = frappe.get_doc("File", fname)
	frappe.local.response.filename = f.file_name
	frappe.local.response.filecontent = f.get_content()
	frappe.local.response.type = "download"


@frappe.whitelist(methods=["POST"])
def review(request, decision, feedback=None):
	req, a = _request(request)
	if not cint(a.can_accept_evidence):
		frappe.throw(_("You cannot accept or return evidence on this engagement."), frappe.PermissionError)
	doc = frappe.get_doc("GRC Evidence Request", req.name)
	if decision == "accept":
		if doc.status != "Submitted":
			frappe.throw(_("Only submitted evidence can be accepted."))
		doc.status = "Accepted"
	elif decision == "return":
		if not (feedback or "").strip():
			frappe.throw(_("Explain what is missing."))
		doc.status = "Open"
		doc.evidence = None
	else:
		frappe.throw(_("Unknown decision."))
	doc.auditor_feedback = (feedback or "")[:2000] or doc.auditor_feedback
	doc.flags.ignore_permissions = True
	doc.save()
	doc.add_comment("Comment", _("Auditor {0} {1} the evidence. {2}").format(frappe.session.user,
		"accepted" if decision == "accept" else "returned", feedback or ""))
	return doc.status


@frappe.whitelist(methods=["POST"])
def raise_request(engagement, title, instructions=None, due_date=None):
	a = _access(engagement)[0]
	if not cint(a.can_raise_requests):
		frappe.throw(_("You cannot raise requests on this engagement."), frappe.PermissionError)
	if not (title or "").strip():
		frappe.throw(_("Title is required."))
	lead = frappe.db.get_value("GRC Audit Engagement", engagement, "lead_auditor") or "Administrator"
	doc = frappe.get_doc({"doctype": "GRC Evidence Request", "title": title.strip()[:140], "engagement": engagement,
		"instructions": (instructions or "")[:2000], "due_date": due_date or frappe.utils.add_days(getdate(), 10),
		"assigned_to": lead, "raised_by_auditor": 1, "status": "Open"})
	doc.flags.ignore_permissions = True
	doc.insert()
	return doc.name
