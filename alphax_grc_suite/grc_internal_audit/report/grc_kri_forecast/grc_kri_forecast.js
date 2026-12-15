frappe.query_reports["GRC KRI Forecast"] = {
	filters: [{ fieldname: "periods_ahead", label: __("Readings Ahead"), fieldtype: "Int", default: 3 }],
};
