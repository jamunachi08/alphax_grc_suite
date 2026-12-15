# Copyright (c) 2026, Neotec Integrated Solutions
"""Consulting actions behind form buttons: start a questionnaire run from a template, adopt the policy library for a client."""

import frappe
from frappe import _
from frappe.utils import cint, today


@frappe.whitelist()
def start_assessment_run(template, client=None, customer_name=None, customer_country=None):
	frappe.has_permission("GRC Assessment Run", "create", throw=True)
	t = frappe.get_doc("GRC Assessment Template", template)
	t.check_permission("read")
	if client and not customer_name:
		customer_name = frappe.db.get_value("GRC Client Profile", client, "client_name") or client
	meta = frappe.get_meta("GRC Assessment Run")
	doc = frappe.new_doc("GRC Assessment Run")
	values = {"assessment_title": f"{t.template_name} — {customer_name or _('New Assessment')}"[:140],
		"assessment_title_ar": t.get("template_name_ar"), "assessment_template": t.name, "customer_name": customer_name,
		"customer_country": customer_country, "client": client, "lead_consultant": frappe.session.user, "status": "Draft",
		"assessment_date": today()}
	doc.update({k: v for k, v in values.items() if meta.has_field(k)})
	rmeta = frappe.get_meta("GRC Assessment Response Item")
	for q in t.get("questions") or []:
		row = {"section": q.get("section"), "question_code": q.get("question_code"), "question_text": q.get("question_text"),
			"question_text_ar": q.get("question_text_ar"), "framework_reference": q.get("framework_reference"),
			"response_type": q.get("response_type"), "weight": q.get("weight"), "recommendation": q.get("expected_evidence"), "max_score": 5}
		doc.append("responses", {k: v for k, v in row.items() if rmeta.has_field(k)})
	doc.insert()
	return doc.name


@frappe.whitelist()
def adopt_policy_library(client=None, only_mandatory=0, policies=None):
	frappe.has_permission("GRC Policy", "create", throw=True)
	if client and not frappe.db.exists("GRC Client Profile", client):
		frappe.throw(_("Client {0} not found.").format(client))
	if isinstance(policies, str):
		policies = frappe.parse_json(policies)
	if not policies:
		filters = {"is_active": 1}
		if cint(only_mandatory):
			filters["is_mandatory"] = 1
		policies = frappe.get_all("GRC Global Policy", filters=filters, pluck="name", order_by="display_order asc")
	created, existing, failed = [], [], []
	for name in policies:
		try:
			policy, is_new = frappe.get_doc("GRC Global Policy", name).adopt_for_client(client)
			(created if is_new else existing).append(policy.name)
		except Exception:
			frappe.log_error(title=f"Policy adoption failed: {name}"[:140])
			failed.append(name)
	return {"created": created, "existing": existing, "failed": failed}
