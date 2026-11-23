frappe.query_reports["GRC Risk Register"] = {
	filters: [
		{ fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company" },
		{ fieldname: "category", label: __("Category"), fieldtype: "Link", options: "GRC Risk Category" },
		{ fieldname: "risk_owner", label: __("Owner"), fieldtype: "Link", options: "User" },
		{ fieldname: "residual_rating", label: __("Residual Rating"), fieldtype: "Select", options: "\nLow\nMedium\nHigh\nCritical" },
		{ fieldname: "asset", label: __("Asset"), fieldtype: "Link", options: "GRC Asset" },
		{ fieldname: "include_closed", label: __("Include Closed"), fieldtype: "Check" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "residual_rating" && data) {
			const c = { Low: "green", Medium: "orange", High: "darkorange", Critical: "red" }[data.residual_rating];
			if (c) value = `<span style="color:${c};font-weight:600">${value}</span>`;
		}
		return value;
	},
};
