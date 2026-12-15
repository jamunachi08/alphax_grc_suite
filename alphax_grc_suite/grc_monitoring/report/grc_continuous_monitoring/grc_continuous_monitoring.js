frappe.query_reports["GRC Continuous Monitoring"] = {
	filters: [
		{ fieldname: "source", label: __("Source"), fieldtype: "Select", options: "\nAutomated Check\nEvidence Rule\nData Analytic" },
		{ fieldname: "only_failing", label: __("Only Failing"), fieldtype: "Check" },
		{ fieldname: "include_manual", label: __("Include Manual Analytics"), fieldtype: "Check" },
	],
	formatter(value, row, column, data, default_formatter) {
		value = default_formatter(value, row, column, data);
		if (column.fieldname === "result" && data && ["Fail", "Error", "Exceptions", __("Fail"), __("Error"), __("Exceptions")].includes(data.result)) {
			value = `<span class="indicator-pill red">${value}</span>`;
		}
		return value;
	},
};
