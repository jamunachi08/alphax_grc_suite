frappe.query_reports["GRC Control Mapping Matrix"] = {
	filters: [
		{ fieldname: "frameworks", label: __("Frameworks"), fieldtype: "MultiSelectList", options: "GRC Framework",
			get_data: (txt) => frappe.db.get_link_options("GRC Framework", txt, { is_active: 1 }),
			description: __("Blank = all active frameworks") },
		{ fieldname: "domain", label: __("Domain"), fieldtype: "Data" },
		{ fieldname: "status", label: __("Lifecycle"), fieldtype: "Select", options: "\nDraft\nDesigned\nImplemented\nOperating" },
		{ fieldname: "only_unmapped", label: __("Only Unmapped Controls"), fieldtype: "Check" },
	],
};
