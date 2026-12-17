# Copyright (c) 2026, Neotec Integrated Solutions
"""Assign assessment requirements to people and let them answer only their own items.

An assignee may have no write access to the assessment itself (a department head answering a few controls), so
answers go through this API, which checks that the item is assigned to the caller and limits what can change."""

import frappe
from frappe import _
from frappe.utils import cint, now_datetime, nowdate

from alphax_grc_suite.utils.permissions import has_app_permission

ANSWER_STATUSES = ("Implemented", "Partially Implemented", "Not Implemented", "Not Applicable")


def _top_group(reqs, name):
	hops = 0
	while reqs.get(name) and reqs[name].parent_requirement and hops < 10:
		name = reqs[name].parent_requirement
		hops += 1
	return name


@frappe.whitelist()
def domains(assessment):
	doc = frappe.get_doc("GRC Assessment", assessment)
	doc.check_permission("read")
	reqs = {r.name: r for r in frappe.get_all("GRC Requirement", filters={"framework": doc.framework},
		fields=["name", "parent_requirement", "ref_id", "title"])}
	out = {}
	for it in doc.items:
		g = _top_group(reqs, it.requirement)
		d = out.setdefault(g, {"domain": g, "label": f"{reqs[g].ref_id or ''} {reqs[g].title or ''}".strip() if reqs.get(g) else g,
			"items": 0, "assigned": 0})
		d["items"] += 1
		d["assigned"] += 1 if it.assigned_to else 0
	return sorted(out.values(), key=lambda d: d["label"])


@frappe.whitelist()
def assign_domain(assessment, domain, user, answer_due=None, only_unassigned=1, notify=1):
	"""Assign every item under a top-level domain (or all items when domain is '*') to a user."""
	doc = frappe.get_doc("GRC Assessment", assessment)
	doc.check_permission("write")
	if not frappe.db.exists("User", {"name": user, "enabled": 1}):
		frappe.throw(_("User {0} is not active.").format(user))
	reqs = {r.name: r for r in frappe.get_all("GRC Requirement", filters={"framework": doc.framework},
		fields=["name", "parent_requirement"])}
	n = 0
	for it in doc.items:
		if domain != "*" and _top_group(reqs, it.requirement) != domain:
			continue
		if cint(only_unassigned) and it.assigned_to:
			continue
		it.assigned_to = user
		it.answer_due = answer_due or it.answer_due or doc.end_date
		n += 1
	doc.save()
	if n and cint(notify) and user != frappe.session.user:
		from alphax_grc_suite.utils.assign import assign

		try:
			assign({"assign_to": [user], "doctype": "GRC Assessment", "name": doc.name,
				"description": _("{0} requirement(s) of {1} assigned to you. Answer them in My Requirements.").format(n, doc.title or doc.name),
				"date": answer_due or doc.end_date})
		except Exception:
			frappe.log_error(title="GRC requirement assignment notice failed")
	return n


@frappe.whitelist()
def my_requirements(status=None, include_answered=0):
	if not has_app_permission():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	filters = {"assigned_to": frappe.session.user, "parenttype": "GRC Assessment"}
	if not cint(include_answered):
		filters["answered_on"] = ("is", "not set")
	if status:
		filters["status"] = status
	items = frappe.get_all("GRC Assessment Item", filters=filters, order_by="answer_due asc, parent asc, idx asc", limit=500,
		fields=["name", "parent", "requirement", "ref_id", "requirement_title", "status", "justification", "answer_due", "answered_on",
			"mapped_controls", "evidence_count"])
	parents = {p.name: p for p in frappe.get_all("GRC Assessment", filters={"name": ("in", list({i.parent for i in items}) or [""])},
		fields=["name", "title", "framework", "status"])}
	guidance = {r.name: r for r in frappe.get_all("GRC Requirement", filters={"name": ("in", list({i.requirement for i in items}) or [""])},
		fields=["name", "guidance", "evidence_hint", "description", "title_ar"])}
	ar = (frappe.local.lang or "").startswith("ar")
	today = nowdate()
	out = []
	for i in items:
		p = parents.get(i.parent)
		if not p or p.status == "Completed":
			continue
		g = guidance.get(i.requirement) or {}
		if ar and g.get("title_ar"):
			i.requirement_title = g.get("title_ar")
		i.update({"assessment_title": p.title or p.name, "framework": p.framework, "guidance": g.get("guidance") or g.get("description"),
			"evidence_hint": g.get("evidence_hint"), "overdue": bool(i.answer_due and str(i.answer_due) < today)})
		out.append(i)
	return out


@frappe.whitelist()
def answer(item, status, justification=None, evidence_url=None):
	row = frappe.db.get_value("GRC Assessment Item", item, ["parent", "parenttype", "assigned_to", "requirement"], as_dict=True)
	if not row or row.parenttype != "GRC Assessment":
		frappe.throw(_("Item not found."), frappe.DoesNotExistError)
	doc = frappe.get_doc("GRC Assessment", row.parent)
	if row.assigned_to != frappe.session.user and not doc.has_permission("write"):
		frappe.throw(_("This requirement is not assigned to you."), frappe.PermissionError)
	if status not in ANSWER_STATUSES:
		frappe.throw(_("Choose one of: {0}").format(", ".join(_(s) for s in ANSWER_STATUSES)))
	if doc.status == "Completed":
		frappe.throw(_("The assessment is completed."))
	if status != "Implemented" and not (justification or "").strip():
		frappe.throw(_("Explain the answer: a justification is required unless the requirement is fully implemented."))
	it = next(i for i in doc.items if i.name == item)
	it.status = status
	if justification is not None:
		it.justification = justification
	it.answered_by = frappe.session.user
	it.answered_on = now_datetime()
	evidence = None
	if evidence_url:
		evidence = frappe.get_doc({"doctype": "GRC Evidence", "title": f"{it.ref_id or it.requirement} · {doc.title or doc.name}"[:140],
			"requirement": it.requirement, "client": doc.client, "attachment": evidence_url, "status": "Valid",
			"review_status": "Pending Review", "collected_on": nowdate(), "collected_by": frappe.session.user,
			"notes": _("Submitted with the answer to {0}").format(doc.name)}).insert(ignore_permissions=True)
		it.evidence_count = cint(it.evidence_count) + 1
	doc.flags.ignore_permissions = True
	doc.save()
	return {"status": it.status, "evidence": evidence and evidence.name, "compliance_pct": doc.compliance_pct}
