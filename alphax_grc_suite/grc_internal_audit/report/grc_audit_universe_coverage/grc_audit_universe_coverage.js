frappe.query_reports["GRC Audit Universe Coverage"] = {
	filters: [
		{ fieldname: "residual_rating", label: __("Rating"), fieldtype: "Select", options: "\nCritical\nHigh\nMedium\nLow" },
		{ fieldname: "rotation_status", label: __("Rotation"), fieldtype: "Select", options: "\nNever Audited\nNot Due\nDue This Year\nOverdue" },
		{ fieldname: "entity_type", label: __("Type"), fieldtype: "Data" },
	],
};
