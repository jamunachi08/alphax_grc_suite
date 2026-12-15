# Copyright (c) 2026, Neotec Integrated Solutions
"""Workpapers: completeness QA, review notes, sign-off with segregation of duties, lock after sign-off."""

import frappe
from frappe import _
from frappe.desk.form.assign_to import add as assign
from frappe.utils import now_datetime, strip_html, today

from alphax_grc_suite.internal_audit import IA_MANAGERS, has_any, require

EVIDENCE_TYPES = ("Testing", "Walkthrough", "Data Analytics", "Design Review")
LOCK_FREE = {"review_notes", "qa_completeness", "qa_gaps"}


def _val(d, f):
	if f.fieldtype in ("Table", "Table MultiSelect"):
		skip = {"name", "owner", "creation", "modified", "modified_by", "parent", "parentfield", "parenttype", "idx", "docstatus"}
		return [{k: v for k, v in r.as_dict().items() if k not in skip and not k.startswith("__")} for r in d.get(f.fieldname) or []]
	return d.get(f.fieldname)


def completeness(doc):
	checks = [
		(bool((doc.objective or "").strip()), _("objective")),
		(bool(strip_html(doc.work_performed or "").strip()), _("work performed")),
		(bool(strip_html(doc.results or "").strip()), _("results")),
		(bool(doc.conclusion), _("conclusion")),
		(bool((doc.source_of_information or "").strip()), _("source of information")),
	]
	if doc.workpaper_type in EVIDENCE_TYPES:
		checks.append((bool(doc.evidence), _("evidence attached")))
	if doc.workpaper_type == "Testing":
		checks.append((bool(doc.procedure), _("linked procedure")))
	if doc.conclusion in ("Exceptions Noted", "Unsatisfactory"):
		checks.append((bool((doc.conclusion_note or "").strip()), _("explanation of exceptions")))
	ok = sum(1 for c, _l in checks if c)
	return round(ok / len(checks) * 100, 1), [label for c, label in checks if not c]


def validate(doc):
	if doc.is_new() and not doc.prepared_by:
		doc.prepared_by = frappe.session.user
		doc.prepared_on = doc.prepared_on or today()
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if before and before.status == "Signed Off" and not doc.flags.reopening:
		changed = [f.fieldname for f in doc.meta.fields if f.fieldtype not in ("Section Break", "Column Break", "Tab Break", "HTML")
			and f.fieldname not in LOCK_FREE and _val(doc, f) != _val(before, f)]
		if changed:
			frappe.throw(_("This workpaper is signed off and locked. An audit manager can reopen it."))
	for n in doc.review_notes:
		if not n.raised_by:
			n.raised_by, n.raised_on = frappe.session.user, now_datetime()
		if (n.response or "").strip() and n.note_status == "Open":
			n.note_status = "Responded"
			n.responded_by = n.responded_by or frappe.session.user
		if n.note_status == "Cleared" and not n.cleared_by:
			if n.raised_by != frappe.session.user and not has_any(IA_MANAGERS):
				frappe.throw(_("Row {0}: only the reviewer who raised a note (or an audit manager) can clear it.").format(n.idx))
			n.cleared_by = frappe.session.user
	if doc.status in ("Ready for Review", "Review Notes Raised") and any(n.note_status == "Open" for n in doc.review_notes):
		doc.status = "Review Notes Raised"
	if doc.status == "Signed Off" and not doc.flags.signing and (not before or before.status != "Signed Off"):
		frappe.throw(_("Use the Sign Off button."))
	doc.qa_completeness, gaps = completeness(doc)
	doc.qa_gaps = ", ".join(gaps) or None


def on_update(doc):
	if doc.procedure:
		frappe.db.set_value("GRC Audit Procedure", doc.procedure, "workpaper", doc.name, update_modified=False)
		if doc.status == "Signed Off":
			frappe.db.set_value("GRC Audit Procedure", doc.procedure, "status", "Reviewed", update_modified=False)
		elif doc.status == "Ready for Review":
			frappe.db.set_value("GRC Audit Procedure", doc.procedure, "status", "Ready for Review", update_modified=False)
	from alphax_grc_suite.internal_audit.engagement import refresh_progress

	refresh_progress(doc.engagement)


@frappe.whitelist()
def submit_for_review(workpaper):
	doc = frappe.get_doc("GRC Audit Workpaper", workpaper)
	doc.check_permission("write")
	if not doc.reviewer:
		frappe.throw(_("Choose a reviewer first."))
	doc.status = "Ready for Review"
	doc.save()
	try:
		assign({"assign_to": [doc.reviewer], "doctype": doc.doctype, "name": doc.name, "description": _("Review workpaper {0}").format(doc.title)})
	except Exception:
		pass
	return doc.status


@frappe.whitelist()
def sign_off(workpaper):
	doc = frappe.get_doc("GRC Audit Workpaper", workpaper)
	user = frappe.session.user
	if user == doc.prepared_by:
		frappe.throw(_("The preparer cannot sign off their own workpaper."))
	if user != doc.reviewer and not has_any(IA_MANAGERS):
		frappe.throw(_("Only the assigned reviewer or an audit manager can sign off."), frappe.PermissionError)
	open_notes = [n.idx for n in doc.review_notes if n.note_status != "Cleared"]
	if open_notes:
		frappe.throw(_("Clear review notes first (rows {0}).").format(", ".join(map(str, open_notes))))
	score, gaps = completeness(doc)
	if gaps:
		frappe.throw(_("The workpaper is incomplete: {0}.").format(", ".join(gaps)))
	doc.flags.signing = True
	doc.status = "Signed Off"
	doc.signed_off_by = user
	doc.signed_off_on = now_datetime()
	doc.save(ignore_permissions=True)
	return doc.status


@frappe.whitelist()
def reopen(workpaper, reason):
	require(IA_MANAGERS, _("reopen a signed-off workpaper"))
	doc = frappe.get_doc("GRC Audit Workpaper", workpaper)
	doc.flags.reopening = True
	doc.status = "Draft"
	doc.signed_off_by = None
	doc.signed_off_on = None
	doc.save(ignore_permissions=True)
	doc.add_comment("Info", _("Reopened after sign-off: {0}").format(reason))
	return doc.status


@frappe.whitelist()
def from_procedure(procedure):
	p = frappe.get_doc("GRC Audit Procedure", procedure)
	p.check_permission("write")
	if p.workpaper:
		return p.workpaper
	wp_type = {"Walkthrough": "Walkthrough", "Design Review": "Design Review", "Data Analytics": "Data Analytics"}.get(p.procedure_type, "Testing")
	body = f"<p><b>Steps</b></p><pre>{frappe.utils.escape_html(p.steps or '')}</pre>"
	if p.sample_size:
		body += f"<p><b>Sample</b>: {p.sample_size} item(s), {p.sampling_method}. {frappe.utils.escape_html(p.sample_basis or '')}</p>"
	if p.attributes:
		body += f"<p><b>Attributes tested</b></p><pre>{frappe.utils.escape_html(p.attributes)}</pre>"
	wp = frappe.get_doc({"doctype": "GRC Audit Workpaper", "engagement": p.engagement, "procedure": p.name, "title": p.title,
		"workpaper_type": wp_type, "objective": p.objective, "work_performed": body, "prepared_by": p.assigned_to or frappe.session.user,
		"prepared_on": today()}).insert()
	p.db_set({"workpaper": wp.name, "status": "In Progress" if p.status == "Not Started" else p.status})
	return wp.name
