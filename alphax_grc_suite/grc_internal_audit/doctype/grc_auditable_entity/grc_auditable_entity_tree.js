frappe.treeview_settings["GRC Auditable Entity"] = {
	breadcrumb: "GRC Internal Audit",
	title: __("Audit Universe"),
	get_tree_root: false,
	root_label: __("Audit Universe"),
	get_tree_nodes: "frappe.desk.treeview.get_children",
	fields: [
		{ fieldtype: "Data", fieldname: "entity_name", label: __("Entity Name"), reqd: true },
		{ fieldtype: "Select", fieldname: "entity_type", label: __("Type"), options: "Business Unit\nFunction\nProcess\nLocation\nLegal Entity\nIT System\nProject\nThird Party\nProgramme" },
		{ fieldtype: "Check", fieldname: "is_group", label: __("Group Node") },
	],
	ignore_fields: ["parent_grc_auditable_entity"],
};
