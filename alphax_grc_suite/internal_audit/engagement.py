# Copyright (c) 2026, Neotec Integrated Solutions
"""Engagement set-up, launch checkpoint, work programme and progress."""

import frappe
from frappe import _
from frappe.desk.form.assign_to import add as assign
from frappe.utils import cint, flt, now_datetime, nowdate, today

from alphax_grc_suite.internal_audit import CAE_ROLES, has_any, require
from alphax_grc_suite.internal_audit import settings as S


def _costs(doc):
	from alphax_grc_suite.internal_audit import IA_MANAGERS

	before = doc.get_doc_before_save() if not doc.is_new() else None
	was_approved = {r.name for r in (before.get("expenses") if before else []) if r.approved}
	for r in doc.get("expenses") or []:
		if r.approved and r.name not in was_approved:
			if not has_any(IA_MANAGERS):
				frappe.throw(_("Only an audit manager or the CAE can approve audit expenses."))
			r.approved_by = frappe.session.user
	doc.labour_cost = sum(flt(t.hours_actual) * flt(t.hourly_rate) for t in doc.get("team") or [])
	doc.expense_total = sum(flt(r.amount) for r in doc.get("expenses") or [] if r.approved)
	doc.actual_cost = flt(doc.labour_cost) + flt(doc.expense_total)
	doc.budget_used_pct = round(doc.actual_cost / flt(doc.budget_amount) * 100, 1) if flt(doc.budget_amount) else 0
	newly_over = flt(doc.budget_amount) and doc.actual_cost > flt(doc.budget_amount) and not (before and before.over_budget)
	doc.over_budget = 1 if flt(doc.budget_amount) and doc.actual_cost > flt(doc.budget_amount) else 0
	if newly_over:
		doc.flags.notify_overrun = True


def on_validate(doc, method=None):
	_costs(doc)
	doc.actual_hours = sum(flt(t.hours_actual) for t in doc.get("team") or [])
	doc.independence_complete = 1 if doc.get("team") and all(t.independence_confirmed for t in doc.team) else 0
	before = doc.get_doc_before_save() if not doc.is_new() else None
	if before and before.status == "Planning" and doc.status in ("Fieldwork", "Reporting") and not doc.launched_on and doc.auditable_entity:
		frappe.throw(_("Use Launch Engagement to move to fieldwork, so the launch checkpoint is recorded."))
	if before and doc.status == "Closed" and before.status != "Closed":
		open_wp = frappe.db.count("GRC Audit Workpaper", {"engagement": doc.name, "status": ["!=", "Signed Off"]})
		if open_wp:
			frappe.throw(_("{0} workpaper(s) are not signed off.").format(open_wp))


def on_update(doc, method=None):
	if doc.flags.notify_overrun:
		for u in frappe.get_all("Has Role", filters={"role": "Chief Audit Executive", "parenttype": "User"}, pluck="parent", distinct=True):
			frappe.get_doc({"doctype": "Notification Log", "for_user": u, "type": "Alert", "document_type": doc.doctype, "document_name": doc.name,
				"subject": _("Budget overrun on {0}: SAR {1:,.0f} spent against SAR {2:,.0f}").format(doc.title, flt(doc.actual_cost), flt(doc.budget_amount))}).insert(ignore_permissions=True)
	if doc.audit_plan:
		total = sum(flt(x) for x in frappe.get_all("GRC Audit Engagement", filters={"audit_plan": doc.audit_plan}, pluck="actual_cost"))
		frappe.db.set_value("GRC Audit Plan", doc.audit_plan, "committed_cost", total, update_modified=False)
	if doc.status == "Closed" and doc.auditable_entity:
		frappe.db.set_value("GRC Auditable Entity", doc.auditable_entity, {"last_audited_on": doc.end_date or nowdate(),
			"last_engagement": doc.name, "last_opinion": doc.opinion}, update_modified=False)
		ent = frappe.get_doc("GRC Auditable Entity", doc.auditable_entity)
		from alphax_grc_suite.internal_audit.universe import rotation

		rotation(ent)
		ent.db_set({"next_audit_due": ent.next_audit_due, "rotation_status": ent.rotation_status,
			"audit_cycle_months": ent.audit_cycle_months}, update_modified=False)
		if doc.audit_plan and doc.plan_item_ref:
			frappe.db.set_value("GRC Audit Plan Item", doc.plan_item_ref, "item_status", "Completed", update_modified=False)


def readiness(doc):
	team = doc.get("team") or []
	checks = [
		("objectives", _("Objectives recorded"), bool((doc.objectives or "").strip())),
		("scope", _("Scope recorded"), bool((doc.scope or "").strip())),
		("criteria", _("Evaluation criteria recorded"), bool((doc.criteria or "").strip())),
		("risks", _("Engagement risk assessment recorded"), bool((doc.engagement_risks or "").strip())),
		("lead", _("Engagement lead on the team"), any(t.team_role == "Engagement Lead" for t in team)),
		("independence", _("Every team member confirmed independence"), bool(team) and all(t.independence_confirmed for t in team)),
		("programme", _("Work programme has procedures"), bool(frappe.db.count("GRC Audit Procedure", {"engagement": doc.name}))),
		("letter", _("Engagement letter issued"), bool(doc.letter_issued_on)),
	]
	if cint(S.get("ia_require_cae_launch")):
		checks.append(("cae", _("Approved by the Chief Audit Executive"), bool(doc.cae_approved_on)))
	return [{"key": k, "label": label, "ok": ok} for k, label, ok in checks]


@frappe.whitelist()
def get_readiness(engagement):
	doc = frappe.get_doc("GRC Audit Engagement", engagement)
	doc.check_permission("read")
	return readiness(doc)


@frappe.whitelist()
def approve_launch(engagement):
	require(CAE_ROLES, _("approve an engagement for launch"))
	doc = frappe.get_doc("GRC Audit Engagement", engagement)
	doc.db_set({"cae_approved_by": frappe.session.user, "cae_approved_on": now_datetime()})
	doc.add_comment("Info", _("Engagement and resourcing approved by the Chief Audit Executive"))
	return True


@frappe.whitelist()
def launch(engagement):
	doc = frappe.get_doc("GRC Audit Engagement", engagement)
	doc.check_permission("write")
	missing = [c["label"] for c in readiness(doc) if not c["ok"]]
	if missing:
		frappe.throw(_("Not ready to launch:") + "<br>• " + "<br>• ".join(missing), title=_("Launch checkpoint"))
	doc.status = "Fieldwork"
	doc.launched_on = now_datetime()
	doc.fieldwork_start = doc.fieldwork_start or today()
	doc.save()
	for p in frappe.get_all("GRC Audit Procedure", filters={"engagement": doc.name, "assigned_to": ["is", "set"]},
		fields=["name", "assigned_to", "due_date", "title"]):
		try:
			assign({"assign_to": [p.assigned_to], "doctype": "GRC Audit Procedure", "name": p.name, "date": p.due_date,
				"description": p.title})
		except Exception:
			pass
	for r in frappe.get_all("GRC Evidence Request", filters={"engagement": doc.name, "assigned_to": ["is", "set"], "status": "Open"},
		fields=["name", "assigned_to", "due_date", "title"]):
		try:
			assign({"assign_to": [r.assigned_to], "doctype": "GRC Evidence Request", "name": r.name, "date": r.due_date, "description": r.title})
		except Exception:
			pass
	return doc.status


def _controls_for(doc):
	controls = []
	if doc.auditable_entity:
		controls += [r.control for r in frappe.get_doc("GRC Auditable Entity", doc.auditable_entity).linked_controls]
	if doc.framework and len(controls) < 5:
		controls += frappe.get_all("GRC Control Mapping", filters={"framework": doc.framework, "parenttype": "GRC Control"},
			pluck="parent", distinct=True, limit=40)
	seen, out = set(), []
	for c in controls:
		if c and c not in seen:
			seen.add(c)
			out.append(c)
	return out


@frappe.whitelist()
def build_work_programme(engagement, with_requests=1):
	from alphax_grc_suite.utils.sampling import suggested_size

	doc = frappe.get_doc("GRC Audit Engagement", engagement)
	doc.check_permission("write")
	auditors = [t.user for t in doc.get("team") or [] if t.team_role in ("Auditor", "Engagement Lead", "Specialist")] or [doc.lead_auditor or frappe.session.user]
	have = {(p.control, p.procedure_type) for p in frappe.get_all("GRC Audit Procedure", filters={"engagement": doc.name},
		fields=["control", "procedure_type"])}
	made = reqs = 0
	due = doc.fieldwork_end or doc.end_date
	entity_owner = frappe.db.get_value("GRC Auditable Entity", doc.auditable_entity, "entity_owner") if doc.auditable_entity else None
	pbc_due = doc.fieldwork_start or doc.start_date or frappe.utils.add_days(today(), 7)
	for i, c in enumerate(_controls_for(doc)):
		ctl = frappe.db.get_value("GRC Control", c, ["title", "objective", "description", "frequency", "evidence_guidance",
			"control_owner", "control_type", "nature"], as_dict=True)
		if not ctl:
			continue
		who = auditors[i % len(auditors)]
		specs = [("Walkthrough", f"Walkthrough and design review: {ctl.title}",
			f"1. Obtain the policy/procedure and process narrative for '{ctl.title}'.\n2. Walk one transaction end to end with the control owner.\n"
			f"3. Confirm the control as designed would meet its objective: {ctl.objective or '-'}\n4. Record design gaps; decide whether they go to testing or straight to findings.",
			"Random", 1),
			("Test of Operating Effectiveness", f"Operating effectiveness: {ctl.title}",
			f"1. Define the population for the period under review.\n2. Select the sample (see Sampling).\n3. For each item verify: {ctl.description or ctl.title}\n"
			"4. Record exceptions and obtain explanations.\n5. Conclude on operating effectiveness.",
			"Random", suggested_size(ctl.frequency))]
		for ptype, title, steps, method, size in specs:
			if (c, ptype) in have:
				continue
			frappe.get_doc({"doctype": "GRC Audit Procedure", "engagement": doc.name, "title": title[:140], "procedure_type": ptype,
				"control": c, "objective": ctl.objective, "steps": steps, "assigned_to": who, "due_date": due,
				"sampling_method": method, "sample_size": size, "procedure_code": f"{i + 1}.{1 if ptype == 'Walkthrough' else 2}"}).insert()
			made += 1
		if cint(with_requests) and not frappe.db.exists("GRC Evidence Request", {"engagement": doc.name, "control": c}):
			frappe.get_doc({"doctype": "GRC Evidence Request", "title": f"Evidence for {ctl.title}"[:140], "control": c,
				"engagement": doc.name, "assigned_to": ctl.control_owner or entity_owner or doc.lead_auditor or frappe.session.user, "due_date": pbc_due,
				"instructions": ctl.evidence_guidance or _("Please provide the documents and system reports that show this control operating during the audit period.")}).insert(ignore_permissions=True)
			reqs += 1
	refresh_progress(doc.name)
	return {"procedures": made, "evidence_requests": reqs}


def refresh_progress(engagement):
	if not engagement or not frappe.db.exists("GRC Audit Engagement", engagement):
		return
	wps = frappe.get_all("GRC Audit Workpaper", filters={"engagement": engagement}, pluck="name")
	open_notes = frappe.db.count("GRC Review Note", {"parent": ["in", wps or [""]], "parenttype": "GRC Audit Workpaper",
		"note_status": ["!=", "Cleared"]})
	frappe.db.set_value("GRC Audit Engagement", engagement, {
		"procedures_total": frappe.db.count("GRC Audit Procedure", {"engagement": engagement, "status": ["!=", "Not Applicable"]}),
		"procedures_done": frappe.db.count("GRC Audit Procedure", {"engagement": engagement, "status": "Reviewed"}),
		"workpapers_total": len(wps),
		"workpapers_signed": frappe.db.count("GRC Audit Workpaper", {"engagement": engagement, "status": "Signed Off"}),
		"open_review_notes": open_notes,
		"evidence_requests_open": frappe.db.count("GRC Evidence Request", {"engagement": engagement, "status": ["in", ["Open", "Submitted"]]}),
	}, update_modified=False)
