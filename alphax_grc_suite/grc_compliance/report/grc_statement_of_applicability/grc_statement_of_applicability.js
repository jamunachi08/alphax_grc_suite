frappe.query_reports["GRC Statement of Applicability"] = {
	filters: [{ fieldname: "assessment", label: __("Assessment"), fieldtype: "Link", options: "GRC Assessment", reqd: 1 }],
};
