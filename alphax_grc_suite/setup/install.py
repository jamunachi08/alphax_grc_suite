"""Idempotent installer and seeder. Safe to run on every migrate:
existing records are never overwritten, only missing ones are added."""

import frappe
from frappe.utils import nowdate

from alphax_grc_suite.setup import seed_data as S


def after_install():
	seed_all()


def after_migrate():
	seed_all()


def before_uninstall():
	pass


def seed_all():
	steps = (_roles, _settings, _levels, _categories, _classifications, _frameworks, _controls,
		_threats, _checks, _questionnaire, _policies, _category_appetite, _obligations,
		_extra_catalogs, _new_controls, _extra_mappings, _checks, _v13_roles, _ingest_mappings, _answers, _courses,
		_trust_settings)
	for step in steps:
		try:
			step()
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"AlphaX GRC seed step {step.__name__} failed")
			if frappe.flags.in_test or frappe.conf.developer_mode:
				raise


def _insert(doc):
	d = frappe.get_doc(doc)
	d.flags.ignore_permissions = True
	d.flags.ignore_mandatory = True
	d.insert()
	return d


def _roles():
	for role in S.ROLES:
		if not frappe.db.exists("Role", role):
			_insert({"doctype": "Role", "role_name": role, "desk_access": 1})


def _settings():
	s = frappe.get_single("GRC Settings")
	if s.get("brand_name"):
		return
	s.brand_name = "AlphaX GRC"
	s.company = frappe.defaults.get_global_default("company")
	s.flags.ignore_permissions = True
	s.save()


def _levels():
	for level, title, ar, freq in S.LIKELIHOOD:
		if not frappe.db.exists("GRC Likelihood Level", title):
			_insert({"doctype": "GRC Likelihood Level", "level": level, "title": title, "title_ar": ar, "frequency_hint": freq})
	for level, title, ar, fin, ops, reg, rep in S.IMPACT:
		if not frappe.db.exists("GRC Impact Level", title):
			_insert({"doctype": "GRC Impact Level", "level": level, "title": title, "title_ar": ar, "financial": fin,
				"operational": ops, "regulatory": reg, "reputational": rep})


def _categories():
	for name, ar in S.RISK_CATEGORIES:
		if not frappe.db.exists("GRC Risk Category", name):
			_insert({"doctype": "GRC Risk Category", "category_name": name, "category_ar": ar})


def _classifications():
	for name, ar, rank, ksa, desc in S.CLASSIFICATIONS:
		if not frappe.db.exists("GRC Data Classification", name):
			_insert({"doctype": "GRC Data Classification", "classification": name, "classification_ar": ar,
				"rank": rank, "in_kingdom_hosting": ksa, "description": desc})


def _frameworks():
	from alphax_grc_suite.grc_governance.doctype.grc_requirement.grc_requirement import requirement_name

	for fw in S.FRAMEWORKS:
		code = fw["framework_code"]
		if not frappe.db.exists("GRC Framework", code):
			_insert({"doctype": "GRC Framework", **{k: v for k, v in fw.items() if k != "requirements"}})
		for seq, (ref, title, level, is_group, parent, desc, title_ar) in enumerate(fw["requirements"], start=1):
			name = requirement_name(code, ref)
			if frappe.db.exists("GRC Requirement", name):
				continue
			_insert({
				"doctype": "GRC Requirement", "framework": code, "ref_id": ref, "title": title, "title_ar": title_ar,
				"level": level, "is_group": is_group, "sequence": seq, "description": desc or None,
				"parent_requirement": requirement_name(code, parent) if parent else None,
				"theme": parent or ref,
			})
		count = frappe.db.count("GRC Requirement", {"framework": code, "is_group": 0})
		frappe.db.set_value("GRC Framework", code, "requirement_count", count, update_modified=False)


def _controls():
	from alphax_grc_suite.grc_governance.doctype.grc_requirement.grc_requirement import requirement_name

	for code, title, domain, ctype, nature, freq, key, cia, objective, activity, maps in S.CONTROLS:
		if frappe.db.exists("GRC Control", code):
			continue
		rows = [{"framework": fw, "requirement": requirement_name(fw, ref), "coverage": "Full"}
			for fw, refs in maps.items() for ref in refs]
		_insert({
			"doctype": "GRC Control", "control_code": code, "title": title, "domain": domain, "control_type": ctype,
			"nature": nature, "frequency": freq, "is_key_control": key, "objective": objective, "description": activity,
			"protects_c": int("C" in cia), "protects_i": int("I" in cia), "protects_a": int("A" in cia),
			"status": "Draft", "mappings": rows,
		})


def _threats():
	for name, ttype, source, ar in S.THREATS:
		if not frappe.db.exists("GRC Threat", name):
			_insert({"doctype": "GRC Threat", "threat_name": name, "threat_type": ttype, "source": source, "threat_name_ar": ar})


def _checks():
	from alphax_grc_suite.monitoring.checks import REGISTRY

	for code, method, control, freq, sev, threshold in S.CHECKS + S.CHECKS_V12:
		if frappe.db.exists("GRC Check", code) or method not in REGISTRY:
			continue
		if control and not frappe.db.exists("GRC Control", control):
			continue  # created on a later pass once the control exists
		_insert({
			"doctype": "GRC Check", "check_code": code, "title": REGISTRY[method]["title"], "check_type": "Built-in",
			"method": method, "control": control, "frequency": freq, "severity": sev, "threshold": threshold,
			"description": REGISTRY[method]["description"], "enabled": 1, "auto_finding": 1, "auto_evidence": 1,
		})


def _questionnaire():
	q = S.VENDOR_QUESTIONNAIRE
	if frappe.db.exists("GRC Questionnaire Template", q["template_name"]):
		return
	_insert({
		"doctype": "GRC Questionnaire Template", "template_name": q["template_name"],
		"template_name_ar": q["template_name_ar"], "purpose": "Third Party",
		"questions": [{"section": s, "question": text, "weight": w, "expected_evidence": ev} for s, text, w, ev in q["questions"]],
	})


def _policies():
	owner = "Administrator"
	for code, title, ar, controls in S.POLICY_STARTERS:
		if frappe.db.exists("GRC Policy", {"policy_code": code}):
			continue
		_insert({
			"doctype": "GRC Policy", "policy_code": code, "title": title, "title_ar": ar, "policy_owner": owner,
			"document_type": "Standard" if "Standard" in title else "Policy", "status": "Draft", "version": "1.0",
			"change_summary": "Starter record created by AlphaX GRC Suite installer — replace with your approved text.",
			"requires_acknowledgement": 1 if code in ("POL-ISP", "POL-AUP", "POL-PRV") else 0,
			"controls": [{"control": c} for c in controls],
		})


def _category_appetite():
	"""Fill appetite only where it is still empty, so customer changes are never overwritten."""
	for name, (level, statement) in S.CATEGORY_APPETITE.items():
		if frappe.db.exists("GRC Risk Category", name) and not frappe.db.get_value("GRC Risk Category", name, "appetite_level"):
			frappe.db.set_value("GRC Risk Category", name, {"appetite_level": level, "appetite_statement": statement})


def _obligations():
	from frappe.utils import add_days

	for title, ar, freq, days, control, fw, reg in S.OBLIGATIONS:
		if frappe.db.exists("GRC Recurring Obligation", {"title": title}):
			continue
		_insert({"doctype": "GRC Recurring Obligation", "title": title, "title_ar": ar, "frequency": freq,
			"next_due": add_days(nowdate(), days), "control": control if frappe.db.exists("GRC Control", control) else None,
			"framework": fw if fw and frappe.db.exists("GRC Framework", fw) else None, "regulator": reg,
			"obligation_owner": "Administrator", "active": 1})


def _extra_catalogs():
	"""v1.2 catalogs shipped as JSON (ISO 22301, ISO/IEC 42001, EU GDPR, SAMA CSF)."""
	import json
	import os

	from alphax_grc_suite.grc_governance.doctype.grc_requirement.grc_requirement import requirement_name

	folder = os.path.join(os.path.dirname(__file__), "catalogs")
	for slug in S.EXTRA_CATALOGS:
		with open(os.path.join(folder, slug + ".json"), encoding="utf-8") as fh:
			data = json.load(fh)
		meta = data["framework"]
		code = meta["framework_code"]
		if not frappe.db.exists("GRC Framework", code):
			_insert({"doctype": "GRC Framework", **meta})
		for seq, r in enumerate(data["requirements"], start=1):
			name = requirement_name(code, r["ref"])
			if frappe.db.exists("GRC Requirement", name):
				continue
			_insert({
				"doctype": "GRC Requirement", "framework": code, "ref_id": r["ref"], "title": r["title"][:140],
				"title_ar": r.get("title_ar"), "level": r["level"], "is_group": r["is_group"], "sequence": seq,
				"parent_requirement": requirement_name(code, r["parent"]) if r.get("parent") else None,
				"description": r.get("description") or None, "guidance": r.get("guidance") or None,
				"evidence_hint": (r.get("evidence_hint") or None), "theme": r.get("parent") or r["ref"],
			})
		frappe.db.set_value("GRC Framework", code, "requirement_count",
			frappe.db.count("GRC Requirement", {"framework": code, "is_group": 0}), update_modified=False)


def _new_controls():
	from alphax_grc_suite.grc_governance.doctype.grc_requirement.grc_requirement import requirement_name

	for code, title, domain, ctype, nature, freq, key, cia, objective, activity, maps in S.NEW_CONTROLS:
		if frappe.db.exists("GRC Control", code):
			continue
		rows = [{"framework": fw, "requirement": requirement_name(fw, ref), "coverage": "Full"}
			for fw, refs in maps.items() for ref in refs if frappe.db.exists("GRC Requirement", requirement_name(fw, ref))]
		_insert({"doctype": "GRC Control", "control_code": code, "title": title, "domain": domain, "control_type": ctype,
			"nature": nature, "frequency": freq, "is_key_control": key, "objective": objective, "description": activity,
			"protects_c": int("C" in cia), "protects_i": int("I" in cia), "protects_a": int("A" in cia),
			"status": "Draft", "mappings": rows})


def _extra_mappings():
	"""Append missing mappings only; customer-added or removed rows elsewhere are left alone."""
	from alphax_grc_suite.grc_governance.doctype.grc_requirement.grc_requirement import requirement_name

	marker = "alphax_grc_suite_v12_mappings"
	if frappe.db.get_default(marker):
		return
	for code, maps in S.EXTRA_MAPPINGS.items():
		if not frappe.db.exists("GRC Control", code):
			continue
		doc = frappe.get_doc("GRC Control", code)
		have = {m.requirement for m in doc.mappings}
		added = False
		for fw, refs in maps.items():
			for ref in refs:
				req = requirement_name(fw, ref)
				if req not in have and frappe.db.exists("GRC Requirement", req):
					doc.append("mappings", {"framework": fw, "requirement": req, "coverage": "Full"})
					have.add(req)
					added = True
		if added:
			doc.flags.ignore_permissions = True
			doc.save()
	frappe.db.set_default(marker, "1")


def _v13_roles():
	for role, desk in S.ROLES_V13:
		if not frappe.db.exists("Role", role):
			_insert({"doctype": "Role", "role_name": role, "desk_access": desk})


def _ingest_mappings():
	for cid, control in S.SCF_MAPPINGS:
		if frappe.db.exists("GRC Control", control) and not frappe.db.exists("GRC Ingest Mapping",
				{"control_framework": "SCF", "control_id": cid}):
			_insert({"doctype": "GRC Ingest Mapping", "control_framework": "SCF", "control_id": cid, "control": control,
				"notes": "AlphaX starter mapping (family level); refine per collector."})


def _answers():
	if not frappe.db.count("GRC Answer"):
		for cat, q, kw, short, ans, control in S.ANSWERS:
			_insert({"doctype": "GRC Answer", "category": cat, "question": q, "question_ar": S.ANSWERS_AR.get(q), "keywords": kw,
				"short_answer": short, "answer": ans, "status": "Draft",
				"controls": [{"control": control}] if frappe.db.exists("GRC Control", control) else []})
	# backfill Arabic phrasing on untouched seeded answers (no modified timestamp bump)
	for q, ar in S.ANSWERS_AR.items():
		for n in frappe.get_all("GRC Answer", filters={"question": q, "question_ar": ("is", "not set")}, pluck="name"):
			frappe.db.set_value("GRC Answer", n, "question_ar", ar, update_modified=False)


def _courses():
	for name, ar, cat, mandatory, renew, due, passing in S.TRAINING_COURSES:
		if not frappe.db.exists("GRC Training Course", name):
			_insert({"doctype": "GRC Training Course", "course_name": name, "course_name_ar": ar, "category": cat,
				"mandatory": mandatory, "renew_months": renew, "due_days": due, "passing_score": passing})


def _trust_settings():
	s = frappe.get_single("GRC Trust Center Settings")
	if s.get("page_title"):
		return
	s.page_title, s.page_title_ar = "Security & Trust Center", "مركز الأمان والثقة"
	s.show_readiness = s.show_policies = s.show_subprocessors = s.show_controls = s.block_free_email = 1
	s.access_link_days, s.max_downloads = 7, 10
	s.intro = "<p>How we protect our customers' data: certifications, policies, controls and the providers we rely on.</p>"
	s.intro_ar = "<p>كيف نحمي بيانات عملائنا: الشهادات والسياسات والضوابط ومزودو الخدمة الذين نعتمد عليهم.</p>"
	s.nda_text = ("<p>Documents shared through this page are confidential. You agree to use them only to evaluate our services, "
		"not to share them outside your organisation, and to delete them when no longer needed.</p>")
	s.flags.ignore_permissions = True
	s.save()


@frappe.whitelist()
def load_demo_data():
	"""Optional demo dataset for presentations (Riyadh logistics company)."""
	frappe.only_for(("System Manager", "GRC Manager"))
	from alphax_grc_suite.setup.demo import create_demo

	return create_demo()
