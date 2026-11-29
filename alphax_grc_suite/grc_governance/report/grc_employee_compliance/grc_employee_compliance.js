frappe.query_reports["GRC Employee Compliance"] = {
	filters: [
		{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department" },
		{ fieldname: "only_gaps", label: __("Only Staff with Open Items"), fieldtype: "Check" },
	],
};
