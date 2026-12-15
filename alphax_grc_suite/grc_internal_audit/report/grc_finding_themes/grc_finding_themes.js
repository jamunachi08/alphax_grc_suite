frappe.query_reports["GRC Finding Themes"] = {
	filters: [
		{ fieldname: "from_date", label: __("Raised Since"), fieldtype: "Date" },
		{ fieldname: "only_open", label: __("Open Only"), fieldtype: "Check" },
	],
};
