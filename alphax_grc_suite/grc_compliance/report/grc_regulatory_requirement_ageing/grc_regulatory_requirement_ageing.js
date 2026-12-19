frappe.query_reports["GRC Regulatory Requirement Ageing"] = {
	filters: [
		{ fieldname: "regulator", label: __("Regulator"), fieldtype: "Link", options: "GRC Regulator" },
		{ fieldname: "requirement_owner", label: __("Owner"), fieldtype: "Link", options: "User" },
		{ fieldname: "risk_rating", label: __("Risk"), fieldtype: "Select", options: "\nCritical\nHigh\nMedium\nLow" },
		{ fieldname: "include_closed", label: __("Include closed"), fieldtype: "Check", default: 0 },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "overdue_days" && data && data.overdue_days > 0) value = `<span style="color:red;font-weight:600">${value}</span>`;
		return value;
	},
};
