frappe.query_reports["GRC AI Usage"] = {
	filters: [
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -90) },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today() },
		{ fieldname: "group_by", label: __("Group By"), fieldtype: "Select", options: "Skill\nProvider\nUser\nReview Status", default: "Skill" },
		{ fieldname: "provider", label: __("Provider"), fieldtype: "Link", options: "GRC AI Provider" },
	],
};
