# Copyright (c) 2026, Neotec Integrated Solutions
"""White-label: remove the former product name from data this app stored, rename seeded records, retire the old
workspace and let the brand default apply. Text with the separate Trust app's name is left alone."""

import frappe

RULES = [("AlphaX GRC Suite", "GRC Suite"), ("AlphaX GRC agent", "Built-in agent"), ("AlphaX GRC", "GRC Suite"),
	("AlphaX practice", "Suite practice"), ("AlphaX Control", "Suite Control"), ("AlphaX content", "Suite content"),
	("AlphaX summaries", "Suite summaries"), ("AlphaX summary", "Suite summary"), ("AlphaX paraphrases", "Suite paraphrases"),
	("AlphaX Third-Party Security & Privacy Questionnaire", "Third-Party Security & Privacy Questionnaire"), ("(AlphaX)", "(Suite)"),
	("AlphaX: ", "Built-in: ")]
TEXT = ("Data", "Small Text", "Text", "Long Text", "Text Editor", "Select", "Code")


def execute():
	modules = frappe.get_all("Module Def", filters={"app_name": "alphax_grc_suite"}, pluck="name")
	for dt in frappe.get_all("DocType", filters={"module": ["in", modules], "is_virtual": 0, "issingle": 0}, pluck="name"):
		meta = frappe.get_meta(dt)
		for df in meta.fields:
			if df.fieldtype not in TEXT or not frappe.db.has_column(dt, df.fieldname):
				continue
			col = f"`{df.fieldname}`"
			if not frappe.db.sql(f"select 1 from `tab{dt}` where {col} like %s and {col} not like %s limit 1", ("%AlphaX%", "%AlphaX Trust%")):
				continue
			for old, new in RULES:
				frappe.db.sql(f"update `tab{dt}` set {col} = replace({col}, %s, %s) where {col} like %s and {col} not like %s",
					(old, new, f"%{old}%", "%AlphaX Trust%"))
	old_q = "AlphaX Third-Party Security & Privacy Questionnaire"
	for dt in ("GRC Vendor Questionnaire Template", "GRC Questionnaire Template"):
		if frappe.db.exists("DocType", dt) and frappe.db.exists(dt, old_q) and not frappe.db.exists(dt, old_q.replace("AlphaX ", "")):
			frappe.rename_doc(dt, old_q, old_q.replace("AlphaX ", ""), force=True)
	for name in frappe.get_all("GRC AI Agent Register", filters={"agent_name": ["like", "AlphaX: %"]}, pluck="name"):
		frappe.rename_doc("GRC AI Agent Register", name, name.replace("AlphaX: ", "Built-in: "), force=True)
	if (frappe.db.get_single_value("GRC Settings", "brand_name") or "").startswith("AlphaX"):
		frappe.db.set_single_value("GRC Settings", "brand_name", "")
	if frappe.db.exists("Workspace", "AlphaX GRC") and frappe.db.exists("Workspace", "GRC"):
		frappe.delete_doc("Workspace", "AlphaX GRC", force=True, ignore_permissions=True)
	from alphax_grc_suite.utils.brand import apply_to_desk

	apply_to_desk()
