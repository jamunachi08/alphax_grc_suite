frappe.query_reports["GRC Audit Resource Utilisation"] = {
	filters: [
		{ fieldname: "audit_plan", label: __("Audit Plan"), fieldtype: "Link", options: "GRC Audit Plan" },
		{ fieldname: "capacity_hours", label: __("Capacity Hours per Auditor"), fieldtype: "Float", default: 1600 },
	],
};
