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
		_extra_catalogs, _new_controls, _extra_mappings, _checks, _v13_roles, _ingest_mappings, _courses,
		_trust_link, _v15_mappings, _risk_library, _policy_pack, _consulting_packs, _internal_audit, _optional_trust_sidebar, _policy_categories, _report_definitions, _v26, _v28, _v29, _v210, _v213, _single_defaults)
	for step in steps:
		try:
			step()
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"GRC Suite seed step {step.__name__} failed")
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
	if s.get("company"):
		return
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
			"change_summary": "Starter record created by GRC Suite installer — replace with your approved text.",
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
	_append_mappings(S.EXTRA_MAPPINGS, "alphax_grc_suite_v12_mappings")


def _v15_mappings():
	_append_mappings(S.V15_MAPPINGS, "alphax_grc_suite_v15_mappings")


def _append_mappings(mapping, marker):
	"""Append missing mappings once per release; customer-added or removed rows are left alone afterwards."""
	from alphax_grc_suite.grc_governance.doctype.grc_requirement.grc_requirement import requirement_name

	if frappe.db.get_default(marker):
		return
	for code, maps in mapping.items():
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


def _risk_library():
	for name, ar, cat, typical, lk, im, treat, cause, event, cons, controls, kri in S.RISK_LIBRARY:
		if frappe.db.exists("GRC Risk Template", name):
			continue
		_insert({"doctype": "GRC Risk Template", "template_name": name, "template_name_ar": ar,
			"category": cat if frappe.db.exists("GRC Risk Category", cat) else None, "applies_to": typical,
			"typical_likelihood": lk if frappe.db.exists("GRC Likelihood Level", lk) else None,
			"typical_impact": im if frappe.db.exists("GRC Impact Level", im) else None, "treatment": treat,
			"cause": cause, "event": event, "consequence": cons, "suggested_kri": kri,
			"suggested_controls": [{"control": c} for c in controls if frappe.db.exists("GRC Control", c)]})


def _policy_pack():
	"""v1.5 starter policy text: fills only empty drafts and adds missing starter policies; never touches edited content."""
	from alphax_grc_suite.setup.policy_pack import POLICIES

	for code, title, ar, doc_type, controls, ack, html in POLICIES:
		name = frappe.db.get_value("GRC Policy", {"policy_code": code})
		if not name:
			_insert({"doctype": "GRC Policy", "policy_code": code, "title": title, "title_ar": ar, "policy_owner": "Administrator",
				"document_type": doc_type, "status": "Draft", "version": "1.0", "requires_acknowledgement": ack,
				"change_summary": "Suite starter text: adapt to your organisation and approve before publishing.",
				"content": html, "controls": [{"control": c} for c in controls if frappe.db.exists("GRC Control", c)]})
			continue
		cur = frappe.db.get_value("GRC Policy", name, ["status", "content"], as_dict=True)
		if cur.status == "Draft" and not (cur.content or "").strip():
			frappe.db.set_value("GRC Policy", name, "content", html, update_modified=False)


def _v13_roles():
	for role, desk in S.ROLES_V13:
		if not frappe.db.exists("Role", role):
			_insert({"doctype": "Role", "role_name": role, "desk_access": desk})


def _ingest_mappings():
	for cid, control in S.SCF_MAPPINGS:
		if frappe.db.exists("GRC Control", control) and not frappe.db.exists("GRC Ingest Mapping",
				{"control_framework": "SCF", "control_id": cid}):
			_insert({"doctype": "GRC Ingest Mapping", "control_framework": "SCF", "control_id": cid, "control": control,
				"notes": "Suite starter mapping (family level); refine per collector."})


def _courses():
	for name, ar, cat, mandatory, renew, due, passing in S.TRAINING_COURSES:
		if not frappe.db.exists("GRC Training Course", name):
			_insert({"doctype": "GRC Training Course", "course_name": name, "course_name_ar": ar, "category": cat,
				"mandatory": mandatory, "renew_months": renew, "due_days": due, "passing_score": passing})


TRUST_PERMS = {"GRC Manager": "rwcd", "GRC Analyst": "rwc", "GRC Viewer": "r"}
TRUST_DOCTYPES = ("Trust Answer", "Trust Questionnaire", "Trust Certification", "Trust Document", "Trust Subprocessor",
	"Trust Access Request", "Trust Center Settings")


def _consulting_packs():
	"""Consulting delivery, KSA regulatory packs and automation content carried over from GRC Suite 2.11 (2.0)."""
	from alphax_grc_suite.consulting.seed import seed_all as seed

	seed()


def _internal_audit():
	"""Internal audit risk factors, GIAS standards, board oversight items and AI skills (2.0)."""
	from alphax_grc_suite.internal_audit.seed import seed_all as seed

	seed()


TRUST_NAV = ("Trust Questionnaire", "Trust Answer", "Trust Access Request", "Trust Document", "Trust Certification",
	"Trust Center Settings", "AlphaX Trust")


def _optional_trust_sidebar():
	"""AlphaX Trust is optional: on sites without it, remove its links from the GRC Suite workspace, its shortcuts and
	the module sidebars (v15 and v16), so every workspace loads and saves. Runs on each migrate, because a workspace
	file update brings the links back. Rows are removed directly, without saving the parent, so a workspace that already
	holds the dead links is repaired too."""
	if "alphax_trust" in frappe.get_installed_apps():
		return
	missing = [t for t in TRUST_NAV if not frappe.db.exists("DocType", t) and not frappe.db.exists("Workspace", t)]
	if not missing:
		return
	workspaces = set(frappe.get_all("Workspace", filters={"module": ["like", "GRC%"]}, pluck="name"))
	if frappe.db.exists("Workspace", "GRC"):
		workspaces.add("GRC")
	for ws in workspaces:
		changed = False
		for child in ("Workspace Link", "Workspace Shortcut"):
			rows = frappe.get_all(child, filters={"parenttype": "Workspace", "parent": ws, "link_to": ["in", missing]}, pluck="name")
			if rows:
				frappe.db.delete(child, {"name": ["in", rows]})
				changed = True
		if changed:
			_renumber_cards(ws)
	for parent in ("Sidebar", "Workspace Sidebar"):
		if not frappe.db.exists("DocType", parent):
			continue
		names = frappe.get_all(parent, filters={"module": ["like", "GRC%"]}, pluck="name") if frappe.get_meta(parent).has_field("module") else []
		if not names:
			continue
		for df in frappe.get_meta(parent).get_table_fields():
			if frappe.get_meta(df.options).has_field("link_to"):
				frappe.db.delete(df.options, {"parenttype": parent, "parent": ["in", names], "link_to": ["in", missing]})
	frappe.clear_cache()


def _renumber_cards(ws):
	"""After links are removed: correct each card's link count, drop cards left empty and their blocks on the page."""
	import json

	links = frappe.get_all("Workspace Link", filters={"parenttype": "Workspace", "parent": ws},
		fields=["name", "type", "label", "idx"], order_by="idx asc")
	cards, current = [], None
	for l in links:
		if l.type == "Card Break":
			current = [l, 0]
			cards.append(current)
		elif current:
			current[1] += 1
	empty = []
	for card, count in cards:
		if count:
			frappe.db.set_value("Workspace Link", card.name, "link_count", count, update_modified=False)
		else:
			frappe.db.delete("Workspace Link", {"name": card.name})
			empty.append(card.label)
	if empty:
		content = frappe.db.get_value("Workspace", ws, "content") or "[]"
		try:
			blocks = [b for b in json.loads(content) if not (b.get("type") == "card" and (b.get("data") or {}).get("card_name") in empty)]
			frappe.db.set_value("Workspace", ws, "content", json.dumps(blocks), update_modified=False)
		except ValueError:
			pass


def _trust_link():
	"""Connect AlphaX Trust: GRC roles get access, starter answers show their Suite controls,
	and the generic starter practices give way to live control areas (once)."""
	from frappe.permissions import add_permission, update_permission_property

	if "alphax_trust" not in frappe.get_installed_apps():
		return
	for dt in TRUST_DOCTYPES:
		if not frappe.db.exists("DocType", dt):
			continue
		single = frappe.db.get_value("DocType", dt, "issingle")
		for role, rights in TRUST_PERMS.items():
			if dt in ("Trust Center Settings", "Trust Access Request") and role != "GRC Manager":
				continue
			if not frappe.db.exists("Custom DocPerm", {"parent": dt, "role": role, "permlevel": 0}):
				add_permission(dt, role, 0)
				for ptype, flag in (("write", "w"), ("create", "c"), ("delete", "d")):
					if flag in rights and not (single and ptype in ("create", "delete")):
						update_permission_property(dt, role, 0, ptype, 1, validate=False)
	for q, control in S.ANSWER_CONTROLS.items():
		for n in frappe.get_all("Trust Answer", filters={"question": q, "backing": ("is", "not set")}, pluck="name"):
			frappe.db.set_value("Trust Answer", n, "backing", f"Suite control {control}", update_modified=False)
	if not frappe.db.get_default("alphax_grc_trust_linked"):
		from alphax_trust.setup.seed import PRACTICES

		s = frappe.get_single("Trust Center Settings")
		if {p.area for p in s.practices} == {p[0] for p in PRACTICES}:
			s.set("practices", [])
			s.flags.ignore_permissions = True
			s.save()
		frappe.db.set_default("alphax_grc_trust_linked", "1")


@frappe.whitelist()
def load_demo_data():
	"""Optional demo dataset for presentations (Riyadh logistics company)."""
	frappe.only_for(("System Manager", "GRC Manager"))
	from alphax_grc_suite.setup.demo import create_demo

	return create_demo()


POLICY_CATEGORIES = (("Information Security", "أمن المعلومات"), ("Cybersecurity", "الأمن السيبراني"), ("Privacy", "الخصوصية"),
	("Risk", "المخاطر"), ("Compliance", "الامتثال"), ("Business Continuity", "استمرارية الأعمال"), ("HR", "الموارد البشرية"),
	("Operations", "العمليات"), ("Finance", "المالية"), ("Governance", "الحوكمة"), ("Third Party", "الأطراف الخارجية"),
	("Artificial Intelligence", "الذكاء الاصطناعي"))


def _policy_categories():
	if not frappe.db.exists("DocType", "GRC Policy Category"):
		return
	for en, ar in POLICY_CATEGORIES:
		if not frappe.db.exists("GRC Policy Category", en):
			frappe.get_doc({"doctype": "GRC Policy Category", "category_name": en, "category_name_ar": ar, "enabled": 1}).insert(
				ignore_permissions=True)


def _report_definitions():
	from alphax_grc_suite.api.studio import seed

	seed()


def _v26():
	from alphax_grc_suite.patches.v2_6.threat_intel_defaults import execute as ti_defaults
	from alphax_grc_suite.setup.v26_seed import seed_v26

	ti_defaults()
	seed_v26()


def _v28():
	from alphax_grc_suite.setup.v28_seed import seed_v28

	seed_v28()


def _v29():
	"""2.9: regulators, concurrence templates and the regulatory change management AI skill."""
	from alphax_grc_suite.setup.v29_seed import seed_all as seed

	seed()


SINGLES = ("GRC Settings", "GRC Identity Settings", "GRC Trust Center Settings")


def _single_defaults():
	"""A field added to a settings page in a release has no stored value on existing sites, so the form shows it empty and the
	first save stores it as off or 0. Fill every such field with its default (only where nothing is stored yet)."""
	for dt in SINGLES:
		if not frappe.db.exists("DocType", dt):
			continue
		stored = set(frappe.db.sql_list("select field from `tabSingles` where doctype=%s", dt))
		for df in frappe.get_meta(dt).fields:
			if df.default in (None, "") or df.fieldname in stored or df.fieldtype in ("Section Break", "Column Break", "Tab Break", "Table", "HTML", "Button"):
				continue
			if str(df.default).startswith(("eval:", "__", ":")) or df.default == "Today":
				continue
			frappe.db.set_single_value(dt, df.fieldname, df.default)


def _v213():
	"""2.13: built-in AI automations."""
	from alphax_grc_suite.ai.automation_seed import seed

	seed()


def _v210():
	"""2.10: ESG metrics, consent purposes, regulator sources, starter agents, identity defaults."""
	from alphax_grc_suite.setup.v210_seed import seed_all as seed

	seed()

