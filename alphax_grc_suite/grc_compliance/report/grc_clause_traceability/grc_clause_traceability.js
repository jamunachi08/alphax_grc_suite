frappe.query_reports["GRC Clause Traceability"] = {
	filters: [
		{ fieldname: "regulator", label: __("Regulator"), fieldtype: "Link", options: "GRC Regulator" },
		{ fieldname: "requirement", label: __("Requirement"), fieldtype: "Link", options: "GRC Compliance Requirement" },
		{ fieldname: "stage", label: __("Stage"), fieldtype: "Select", options: "\nReceived\nAssessment\nDesign\nDelivery\nValidation\nApproval\nReleased\nMonitoring\nClosed\nReopened\nClosed - Not Applicable" },
		{ fieldname: "client", label: __("Client"), fieldtype: "Link", options: "GRC Client Profile" },
	],
};
