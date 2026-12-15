"""Remove the GRC Maturity module (dropped from AlphaX GRC Suite in 2.5).

Every GRC Maturity record is first saved to a private JSON file (File list, attached to nothing, named
grc-maturity-backup-<date>.json), then the module's tables, DocTypes, roles, report, print format,
workspace and sidebar are deleted. Safe to run more than once.
"""

import json

import frappe
from frappe.utils import now_datetime

MODULE = "GRC Maturity"
ROLES = ("GRC Maturity Manager", "GRC Maturity Consultant", "GRC Maturity Respondent")


def execute():
	tables = [t for t in frappe.db.sql_list("show tables") if t.startswith("tabGRC Maturity")]
	single_rows = frappe.db.sql("select doctype, field, value from `tabSingles` where doctype like 'GRC Maturity%%'", as_dict=True)
	if tables or single_rows:
		_backup(tables, single_rows)

	for dt in frappe.get_all("DocType", filters={"module": MODULE}, pluck="name"):
		frappe.delete_doc("DocType", dt, force=1, ignore_missing=True, ignore_permissions=True)
	for t in [t for t in frappe.db.sql_list("show tables") if t.startswith("tabGRC Maturity")]:
		frappe.db.sql_ddl(f"drop table if exists `{t}`")
	frappe.db.sql("delete from `tabSingles` where doctype like 'GRC Maturity%%'")

	for doctype, filters in (("Report", {"module": MODULE}), ("Print Format", {"module": MODULE}), ("Page", {"module": MODULE}),
			("Workspace", {"module": MODULE}), ("Workspace Sidebar", {"module": MODULE}), ("Web Form", {"module": MODULE}),
			("Notification", {"module": MODULE})):
		if not frappe.db.exists("DocType", doctype) or not frappe.db.has_column(doctype, "module"):
			continue
		for name in frappe.get_all(doctype, filters=filters, pluck="name"):
			frappe.delete_doc(doctype, name, force=1, ignore_missing=True, ignore_permissions=True)

	for role in ROLES:
		if frappe.db.exists("Role", role):
			frappe.db.delete("Has Role", {"role": role})
			frappe.db.delete("Custom DocPerm", {"role": role})
			frappe.delete_doc("Role", role, force=1, ignore_missing=True, ignore_permissions=True)

	if frappe.db.exists("Module Def", MODULE):
		frappe.delete_doc("Module Def", MODULE, force=1, ignore_missing=True, ignore_permissions=True)
	frappe.clear_cache()


def _backup(tables, single_rows):
	data = {"exported_on": str(now_datetime()), "note": "GRC Maturity data removed from AlphaX GRC Suite 2.5",
		"singles": single_rows, "tables": {}}
	for t in tables:
		data["tables"][t[3:]] = frappe.db.sql(f"select * from `{t}`", as_dict=True)
	rows = sum(len(v) for v in data["tables"].values())
	if not rows and not single_rows:
		return
	name = f"grc-maturity-backup-{now_datetime().strftime('%Y%m%d-%H%M%S')}.json"
	frappe.get_doc({"doctype": "File", "file_name": name, "is_private": 1,
		"content": json.dumps(data, default=str, ensure_ascii=False, indent=1)}).insert(ignore_permissions=True)
	print(f"GRC Maturity: {rows} record(s) saved to private file {name} before removal")
