frappe.query_reports["GRC Document Archive"] = {
	filters: [
		{ fieldname: "search", label: __("File name contains"), fieldtype: "Data" },
		{ fieldname: "doctype_name", label: __("Record Type"), fieldtype: "Link", options: "DocType", get_query: () => ({ filters: { name: ["like", "GRC %"] } }) },
		{ fieldname: "from_date", label: __("Uploaded Since"), fieldtype: "Date" },
		{ fieldname: "limit", label: __("Max Rows"), fieldtype: "Int", default: 500 },
	],
};
