"""2.0: one master app. Backfill the new internal-audit links on existing records; seeding of the new packs runs in after_migrate."""

import frappe


def execute():
	if frappe.db.has_column("GRC Finding", "engagement"):
		frappe.db.sql("""update `tabGRC Finding` set engagement = source_name
			where source_doctype = 'GRC Audit Engagement' and ifnull(source_name, '') != '' and ifnull(engagement, '') = ''""")
	if frappe.db.has_column("GRC Audit Plan Item", "item_status"):
		frappe.db.sql("""update `tabGRC Audit Plan Item` i join `tabGRC Audit Engagement` e on e.name = i.engagement
			set i.item_status = case when e.status = 'Closed' then 'Completed' else 'In Progress' end
			where ifnull(i.engagement, '') != ''""")
		frappe.db.sql("""update `tabGRC Audit Plan Item` set plan_year_item = (select plan_year from `tabGRC Audit Plan` p where p.name = parent)
			where ifnull(plan_year_item, 0) = 0 and parenttype = 'GRC Audit Plan'""")
	if frappe.db.has_column("GRC Action", "original_due_date"):
		frappe.db.sql("update `tabGRC Action` set original_due_date = due_date where original_due_date is null and due_date is not null")
