# Copyright (c) 2026, Neotec Integrated Solutions
"""Idempotent seeding for the consulting, KSA regulatory and automation packs.
Only missing records are inserted; nothing a user edited is overwritten."""

import json
import os

import frappe
from frappe.utils import add_days, today

from alphax_grc_suite.consulting import legacy_data as L

DATA = os.path.join(os.path.dirname(__file__), "data")


def _ins(doc, exists=None):
	if exists and frappe.db.exists(doc["doctype"], exists):
		return None
	d = frappe.get_doc(doc)
	d.flags.ignore_permissions = True
	d.flags.ignore_mandatory = True
	d.flags.ignore_links = True
	try:
		d.insert()
		return d
	except frappe.DuplicateEntryError:
		return None
	except Exception:
		# one bad row must not stop the rest of the pack
		frappe.log_error(title=f"AlphaX GRC seed row skipped: {doc.get('doctype')}")
		return None


def seed_all():
	for step in (_nca_libraries, _nca_ecc_documents, _nca_tool_mappings, _nca_reviews, _technology_controls,
		_isms_documents, _sacs002, _audit_firms, _sama, _phase_templates, _assessment_templates, _evidence_rules,
		_ciso_kpis, _global_policies, _plan_templates):
		try:
			step()
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"AlphaX GRC consulting seed {step.__name__} failed")
			if frappe.flags.in_test:
				raise


def _nca_libraries():
	for kind, doctype, rows in (("Policy", "GRC NCA Policy Library", L.NCA_POLICY_LIBRARY),
		("Standard", "GRC NCA Standard Library", L.NCA_STANDARD_LIBRARY),
		("Procedure", "GRC NCA Procedure Library", L.NCA_PROCEDURE_LIBRARY), ("Form", "GRC NCA Form Library", L.NCA_FORM_LIBRARY)):
		for code, name, cat, ecc, word_url, pdf_url in rows:
			_ins({"doctype": doctype, "template_code": code, "template_name": name, "kind": kind, "category": cat,
				"ecc_controls": ecc, "official_word_url": word_url, "official_pdf_url": pdf_url, "is_active": 1,
				"version": "Latest (NCA)"}, {"template_code": code})


def _nca_ecc_documents():
	for ctrl, title, title_ar, desc in L.NCA_ECC_DOCUMENTS:
		_ins({"doctype": "GRC NCA ECC Document", "control_number": ctrl, "document_title": title, "document_title_ar": title_ar,
			"control_description": desc, "status": "To Do", "approval_authority": "Authorizing Official",
			"review_frequency": "Annually"}, {"control_number": ctrl, "client": ["is", "not set"]})


def _nca_tool_mappings():
	for ctrl, summary, cats in L.NCA_ECC_TOOL_MAPPINGS:
		_ins({"doctype": "GRC NCA ECC Tool Mapping", "control_number": ctrl, "control_summary": summary,
			"recommended_categories": cats, "coverage_status": "Not Assessed", "tool_in_place": 0},
			{"control_number": ctrl, "client": ["is", "not set"]})


def _nca_reviews():
	offset = {"Monthly": 30, "3 Months": 90, "6 Months": 180}
	for ctrl, subject, freq in L.NCA_ECC_REVIEWS:
		_ins({"doctype": "GRC NCA ECC Review Calendar", "control_number": ctrl, "review_subject": subject, "frequency": freq,
			"next_scheduled": add_days(today(), offset.get(freq, 365)), "status": "Scheduled"},
			{"control_number": ctrl, "review_subject": subject, "client": ["is", "not set"]})


def _technology_controls():
	if frappe.db.count("GRC Technology Control"):
		return
	for row in L.TECHNOLOGY_CONTROLS:
		_ins({"doctype": "GRC Technology Control", **row})


def _isms_documents():
	for clause, clause_name, title, doc_type, section in L.ISMS_DOCUMENTS:
		_ins({"doctype": "GRC ISMS Document Register", "clause_number": clause, "clause_name": clause_name,
			"document_title": title, "document_type": doc_type, "iso_section": section, "document_status": "Not Started",
			"mandatory": 1, "version": "1.0"}, {"clause_number": clause, "document_title": title, "client": ["is", "not set"]})


def _sacs002():
	for code, title, domain, sub, req in L.SACS002_PLACEHOLDER_CONTROLS:
		_ins({"doctype": "GRC Aramco SACS002 Control", "control_id": code, "control_title": title, "domain": domain,
			"sub_domain": sub, "applicability_tier": "All Tiers", "is_placeholder": 1, "requirement_text": req,
			"is_active": 1, "source_version": "Public summary (placeholder)"}, {"control_id": code})


def _audit_firms():
	for code, name, country, notes in L.AUDIT_FIRM_PLACEHOLDERS:
		_ins({"doctype": "GRC Aramco Audit Firm", "firm_code": code, "firm_name": name, "country": country,
			"accreditation_status": "Unverified", "is_active": 1, "internal_notes": notes}, {"firm_code": code})


def _sama():
	with open(os.path.join(DATA, "sama_csf_catalog.json"), encoding="utf-8") as fh:
		data = json.load(fh)
	for row in data.get("subdomains", []):
		_ins({"doctype": "GRC SAMA Subdomain", "code": row["code"], "subdomain_title": row["title"], "domain": row["domain"],
			"domain_title": row["domain_title"], "control_considerations": row.get("control_considerations") or 0,
			"excluded_for_non_banks": 1 if row.get("excluded_for_non_banks") else 0, "is_active": 1}, row["code"])
	for row in data.get("deliverables", []):
		name = f"SAMA-DEL-{row['sl']:03d}"
		if frappe.db.exists("GRC SAMA Deliverable", name):
			continue
		d = frappe.new_doc("GRC SAMA Deliverable")
		d.update({"sl_no": row["sl"], "deliverable_title": row["title"], "description": row.get("description") or "",
			"is_master": 1, "status": "Not Started",
			"subdomain": row.get("subdomain") if frappe.db.exists("GRC SAMA Subdomain", row.get("subdomain") or "") else None})
		d.name = name
		d.flags.name_set = True
		d.flags.ignore_permissions = True
		d.flags.ignore_mandatory = True
		d.insert()


def _phase_templates():
	with open(os.path.join(DATA, "engagement_phase_templates.json"), encoding="utf-8") as fh:
		entries = json.load(fh)
	for e in entries:
		if not e.get("engagement_type") or not e.get("phase_number"):
			continue
		doc = {k: v for k, v in e.items() if k != "default_checklist_items"}
		doc["doctype"] = "GRC Engagement Phase Template"
		doc["is_active"] = 1
		doc["default_checklist_items"] = e.get("default_checklist_items") or []
		_ins(doc, {"engagement_type": e["engagement_type"], "phase_number": e["phase_number"]})


def _assessment_templates():
	from alphax_grc_suite.consulting.engagement_automation import _resolve_framework

	for item in L.ASSESSMENT_TEMPLATES:
		if frappe.db.exists("GRC Assessment Template", {"template_code": item["template_code"]}):
			continue
		payload = {k: v for k, v in item.items() if k not in ("questions", "framework")}
		payload["framework"] = _resolve_framework(item.get("framework"))
		_ins({"doctype": "GRC Assessment Template", **payload, "questions": item.get("questions", [])})


def _evidence_rules():
	if frappe.db.count("GRC Evidence Rule"):
		return
	for rule in L.SAMPLE_EVIDENCE_RULES:
		if frappe.db.exists("DocType", rule.get("source_doctype") or ""):
			_ins({"doctype": "GRC Evidence Rule", **rule, "is_active": 0})


KPI_DOMAINS = {"Access Control": "Identity and Access Management", "Compliance": "Cybersecurity Assurance & Compliance",
	"Awareness & Training": "Awareness", "Third-Party Risk": "Third Party Cybersecurity"}


def _ciso_kpis():
	for row in L._STANDARD_CISO_KPIS:
		row = dict(row, cybersecurity_domain=KPI_DOMAINS.get(row.get("cybersecurity_domain"), row.get("cybersecurity_domain")))
		_ins({"doctype": "GRC KPI", **row}, {"indicator_name": row["indicator_name"], "client": ["is", "not set"]})


def _global_policies():
	from alphax_grc_suite.consulting import policies

	policies.seed_global_policies()
	policies.import_from_nca_library()


def _plan_templates():
	from alphax_grc_suite.consulting import plans

	plans.seed_plan_templates()
