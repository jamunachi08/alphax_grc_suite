frappe.query_reports["GRC ATTACK Coverage"] = {
	filters: [
		{ fieldname: "tactic", label: __("Tactic"), fieldtype: "Link", options: "GRC ATTACK Tactic" },
		{ fieldname: "only_threats", label: __("Only techniques in the threat register"), fieldtype: "Check" },
		{ fieldname: "only_gaps", label: __("Only gaps"), fieldtype: "Check" },
		{ fieldname: "include_subtechniques", label: __("Include sub-techniques"), fieldtype: "Check" },
	],
};
