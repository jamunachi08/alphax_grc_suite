"""1.4: remove the empty "GRC Trust" module and its navigation once its DocTypes have moved to AlphaX Trust.
The 1.3 data tables are not dropped."""

import frappe

OLD = ["GRC Trust Center Settings", "GRC Certification", "GRC Trust Document", "GRC Trust Access Request",
	"GRC Trust Access Document", "GRC Trust Download", "GRC Answer", "GRC Customer Questionnaire", "GRC Customer Question"]


def execute():
	for dt in OLD:
		if frappe.db.exists("DocType", dt):
			frappe.delete_doc("DocType", dt, force=True, ignore_missing=True)
	for doctype in ("Workspace Sidebar", "Sidebar"):
		if frappe.db.exists("DocType", doctype) and frappe.db.exists(doctype, "GRC Trust"):
			frappe.delete_doc(doctype, "GRC Trust", force=True, ignore_missing=True)
	if frappe.db.exists("Module Def", "GRC Trust") and not frappe.db.exists("DocType", {"module": "GRC Trust"}):
		frappe.delete_doc("Module Def", "GRC Trust", force=True, ignore_missing=True)
