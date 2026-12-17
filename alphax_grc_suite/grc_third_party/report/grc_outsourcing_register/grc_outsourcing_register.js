frappe.query_reports["GRC Outsourcing Register"] = {
	filters: [
		{ fieldname: "only_outsourcing", label: __("Only outsourcing"), fieldtype: "Check", default: 1 },
		{ fieldname: "only_material", label: __("Only material"), fieldtype: "Check" },
		{ fieldname: "include_ended", label: __("Include ended contracts"), fieldtype: "Check" },
	],
};
