frappe.query_reports["GRC Asset Summary"] = {
	filters: [
		{ fieldname: "group_by", label: __("Group By"), fieldtype: "Select", options: "Asset Type\nClassification\nHosting\nCriticality\nDepartment\nCompany", default: "Asset Type" },
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{ fieldname: "include_retired", label: __("Include Retired"), fieldtype: "Check" },
	],
};
