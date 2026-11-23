frappe.query_reports["GRC Compliance Calendar"] = {
	filters: [
		{ fieldname: "days", label: __("Next N Days"), fieldtype: "Int", default: 90 },
		{ fieldname: "include_overdue", label: __("Include Overdue"), fieldtype: "Check", default: 1 },
		{ fieldname: "owner", label: __("Owner"), fieldtype: "Link", options: "User" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "days" && data) value = `<span style="color:${data.days < 0 ? "red" : data.days <= 30 ? "darkorange" : "inherit"};font-weight:600">${value}</span>`;
		return value;
	},
};
