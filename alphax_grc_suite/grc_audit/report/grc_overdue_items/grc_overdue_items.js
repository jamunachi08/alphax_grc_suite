frappe.query_reports["GRC Overdue Items"] = {
	filters: [{ fieldname: "owner", label: __("Owner"), fieldtype: "Link", options: "User" }],
};
