frappe.query_reports["GRC Framework Coverage"] = {
	filters: [
		{ fieldname: "framework", label: __("Framework"), fieldtype: "Link", options: "GRC Framework", reqd: 1 },
		{ fieldname: "compare_with", label: __("Compare With"), fieldtype: "Link", options: "GRC Framework",
			description: __("Show which requirements of a second framework the same controls satisfy (map once, comply many).") },
		{ fieldname: "only_gaps", label: __("Only Gaps"), fieldtype: "Check" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "state" && data) {
			const c = { Covered: "green", "Partially covered": "orange", "Not covered": "red" }[data.state];
			value = `<span style="color:${c};font-weight:600">${value}</span>`;
		}
		return value;
	},
};
