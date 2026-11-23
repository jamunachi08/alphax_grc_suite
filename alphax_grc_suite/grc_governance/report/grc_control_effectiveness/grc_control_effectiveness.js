frappe.query_reports["GRC Control Effectiveness"] = {
	filters: [
		{ fieldname: "domain", label: __("Domain"), fieldtype: "Data" },
		{ fieldname: "key_only", label: __("Key Controls Only"), fieldtype: "Check" },
	],
};
