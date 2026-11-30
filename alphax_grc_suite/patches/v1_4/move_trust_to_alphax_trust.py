"""1.4: Trust Center, NDA access, answer library and customer questionnaires moved to the AlphaX Trust app.

Runs before the model sync, while the 1.3 tables are still described:
1. installs AlphaX Trust on the site if it is not installed yet,
2. copies every 1.3 record (names kept, so links, series and emailed access links keep working),
3. repoints attachments, comments, versions, assignments and shares to the new DocTypes.
The 1.3 tables are left in place untouched as a backup."""

import frappe
from frappe.utils import cint

PAIRS = [  # (1.3 DocType, AlphaX Trust DocType)
	("GRC Certification", "Trust Certification"),
	("GRC Trust Document", "Trust Document"),
	("GRC Trust Access Request", "Trust Access Request"),
	("GRC Trust Access Document", "Trust Access Document"),
	("GRC Trust Download", "Trust Download"),
	("GRC Answer", "Trust Answer"),
	("GRC Customer Questionnaire", "Trust Questionnaire"),
	("GRC Customer Question", "Trust Questionnaire Question"),
]
PARENT = dict(PAIRS)
SETTINGS_FIELDS = ("enabled", "page_title", "page_title_ar", "security_email", "show_readiness", "show_policies",
	"show_subprocessors", "intro", "intro_ar", "nda_text", "access_link_days", "max_downloads", "block_free_email",
	"auto_approve_domains")
REFERENCES = [("File", "attached_to_doctype"), ("Comment", "reference_doctype"), ("Version", "ref_doctype"),
	("ToDo", "reference_type"), ("Communication", "reference_doctype"), ("DocShare", "share_doctype")]


def execute():
	legacy = [old for old, _new in PAIRS if frappe.db.table_exists(old)]
	has_settings = _legacy_settings()
	if not legacy and not has_settings:
		return  # fresh 1.4 install or already moved
	_ensure_trust_installed()
	for old, new in PAIRS:
		if frappe.db.table_exists(old):
			_copy(old, new)
	_settings()
	_repoint()
	frappe.db.commit()


def _ensure_trust_installed():
	if "alphax_trust" in frappe.get_installed_apps():
		return
	if "alphax_trust" not in frappe.get_all_apps():
		frappe.throw("AlphaX GRC Suite 1.4 moves the Trust Center to the AlphaX Trust app. Add alphax_trust to this bench "
			"(bench get-app, or add it to the Frappe Cloud bench group), then run migrate again. No data has been changed.")
	from frappe.installer import install_app

	install_app("alphax_trust", set_as_patched=True)


def _cols(doctype):
	return set(frappe.db.get_table_columns(doctype))


def _insert(doctype, row):
	cols = list(row)
	frappe.db.sql(f"insert into `tab{doctype}` ({', '.join(f'`{c}`' for c in cols)}) values ({', '.join(['%s'] * len(cols))})",
		[row[c] for c in cols])


def _copy(old, new):
	common = _cols(old) & _cols(new)
	existing = set(frappe.db.sql_list(f"select name from `tab{new}`"))
	moved = 0
	for r in frappe.db.sql(f"select * from `tab{old}`", as_dict=True):
		if r.name in existing:
			continue
		row = {c: r[c] for c in common}
		if r.get("parenttype"):
			row["parenttype"] = PARENT.get(r.parenttype, r.parenttype)
		row.update(_extra(old, r))
		_insert(new, row)
		moved += 1
	print(f"AlphaX Trust: {moved} {old} → {new}")


def _extra(old, r):
	if old == "GRC Certification" and r.get("framework"):
		return {"standard": frappe.db.get_value("GRC Framework", r.framework, "title") or r.framework}
	if old == "GRC Customer Questionnaire" and r.get("customer"):
		return {"party_type": "Customer", "party": r.customer}
	if old == "GRC Answer":
		refs = []
		if frappe.db.table_exists("GRC Policy Control"):
			codes = frappe.db.sql_list("select control from `tabGRC Policy Control` where parenttype='GRC Answer' and parent=%s order by idx",
				r.name)
			if codes:
				refs.append("AlphaX control " + ", ".join(c for c in codes if c))
		for field, label in (("framework", "Framework"), ("policy", "Policy"), ("evidence", "Evidence")):
			if r.get(field):
				refs.append(f"{label} {r[field]}")
		return {"backing": "\n".join(refs) or None}
	return {}


def _legacy_settings():
	return {d.field: d.value for d in frappe.db.sql(
		"select field, value from `tabSingles` where doctype='GRC Trust Center Settings'", as_dict=True)}


def _settings():
	old = _legacy_settings()
	if not old:
		return
	s = frappe.get_single("Trust Center Settings")
	for f in SETTINGS_FIELDS:
		if f in old and old[f] not in (None, ""):
			s.set(f, old[f])
	if "show_controls" in old:
		s.show_practices = cint(old["show_controls"])
	s.set("practices", [])  # the Suite publishes its live control areas instead of starter practices
	g = frappe.get_cached_doc("GRC Settings") if frappe.db.exists("DocType", "GRC Settings") else None
	url = (g.get("ai_base_url") or "") if g else ""
	if g and cint(g.get("ai_review_enabled")) and g.get("ai_model") and url.startswith(("https://", "http://localhost", "http://127.0.0.1")):
		s.ai_enabled, s.ai_base_url, s.ai_model = 1, g.ai_base_url, g.ai_model
		key = g.get_password("ai_api_key", raise_exception=False)
		if key:
			s.ai_api_key = key
	s.flags.ignore_permissions = True
	s.flags.ignore_mandatory = True
	s.save()
	frappe.db.set_default("alphax_grc_trust_linked", "1")


def _repoint():
	for old, new in PAIRS:
		for doctype, field in REFERENCES:
			if frappe.db.table_exists(doctype) and field in _cols(doctype):
				frappe.db.sql(f"update `tab{doctype}` set `{field}`=%s where `{field}`=%s", (new, old))
