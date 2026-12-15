frappe.query_reports["GRC ITGC Progress"] = {
	filters: [
		{ fieldname: "framework", label: __("Framework"), fieldtype: "Link", options: "GRC Framework", default: "SOX-ITGC" },
		{ fieldname: "tested_since", label: __("Tested Since"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -365) },
		{ fieldname: "result", label: __("Result"), fieldtype: "Select", options: "\nPass\nPass with Exceptions\nFail\nPartly Tested\nNot Tested\nNo Control" },
	],
};
