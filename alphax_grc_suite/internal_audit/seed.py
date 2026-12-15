# Copyright (c) 2026, Neotec Integrated Solutions
"""Idempotent seeding for internal audit and the AI skills. Existing records are never overwritten."""

import frappe

from alphax_grc_suite.internal_audit import seed_data as D


def seed_all():
	for step in (_roles, _settings, _risk_factors, _gias, _oversight, _skills):
		try:
			step()
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"AlphaX GRC internal audit seed {step.__name__} failed")
			if frappe.flags.in_test:
				raise


def _ins(doc):
	d = frappe.get_doc(doc)
	d.flags.ignore_permissions = True
	d.flags.ignore_mandatory = True
	d.insert()


def _roles():
	for r in D.ROLES:
		if not frappe.db.exists("Role", r):
			_ins({"doctype": "Role", "role_name": r, "desk_access": 1})


def _settings():
	s = frappe.get_single("GRC Settings")
	if s.get("ia_defaults_applied"):
		return
	from alphax_grc_suite.internal_audit.settings import DEFAULTS

	for k, v in DEFAULTS.items():
		if not s.get(k):
			s.set(k, v)
	s.ia_alerts_from_checks = 1
	s.ia_require_cae_launch = 1
	s.ia_report_requires_actions = 1
	s.ia_defaults_applied = 1
	s.flags.ignore_permissions = True
	s.flags.ignore_mandatory = True
	s.save()


def _risk_factors():
	for name, ar, cat, w, g1, g3, g5, src in D.RISK_FACTORS:
		if not frappe.db.exists("GRC Audit Risk Factor", name):
			_ins({"doctype": "GRC Audit Risk Factor", "factor_name": name, "factor_name_ar": ar, "category": cat, "weight": w,
				"guide_1": g1, "guide_3": g3, "guide_5": g5, "data_sources": src, "enabled": 1})


def _gias():
	for code, title, ar, domain, principle, level, check, summary in D.GIAS:
		if not frappe.db.exists("GRC GIAS Standard", code):
			_ins({"doctype": "GRC GIAS Standard", "standard_code": code, "title": title, "title_ar": ar, "domain": domain,
				"principle": principle, "level": level, "automated_check": check or None, "summary": summary, "enabled": 1})


def _oversight():
	if frappe.db.count("GRC Board Oversight Item"):
		return
	for title, ar, std, freq, desc in D.OVERSIGHT:
		_ins({"doctype": "GRC Board Oversight Item", "title": title, "title_ar": ar, "gias_standard": std if frappe.db.exists("GRC GIAS Standard", std) else None,
			"frequency": freq, "description": desc})


def _skills():
	from alphax_grc_suite.ai import skills as K

	for code, title, agent, cls, out, task, schema in K.SKILLS:
		if not frappe.db.exists("GRC AI Skill", code):
			_ins({"doctype": "GRC AI Skill", "skill_code": code, "title": title, "agent": agent, "data_classification": cls,
				"output_format": out, "system_prompt": K.SYSTEM, "user_prompt": K.prompt(task, schema), "output_schema": schema,
				"requires_review": 1, "enabled": 1})
