frappe.query_reports["GRC Decision Ledger"] = {
	filters: [
		{ fieldname: "from_date", label: __("From"), fieldtype: "Date", default: frappe.datetime.add_days(frappe.datetime.get_today(), -30) },
		{ fieldname: "to_date", label: __("To"), fieldtype: "Date", default: frappe.datetime.get_today() },
		{ fieldname: "event_type", label: __("Event"), fieldtype: "Select",
			options: "\nFinding Opened\nFinding Recurred\nFinding Resolved\nFinding Reopened\nPriority Changed\nRisk Rating Changed\nControl Effectiveness Changed\nException Applied\nException Expired\nAcceptance Approved\nAcceptance Expired\nEscalated\nCheck Failed\nCheck Passed" },
		{ fieldname: "reference_doctype", label: __("DocType"), fieldtype: "Link", options: "DocType" },
	],
	onload(report) {
		report.page.add_inner_button(__("Verify Hash Chain"), () =>
			frappe.call("alphax_grc_suite.utils.ledger.verify_chain").then((r) => {
				const v = r.message;
				frappe.msgprint(v.ok ? __("Ledger intact: {0} entries verified.", [v.checked])
					: __("Ledger broken at {0} after {1} entries: {2}", [v.broken_at, v.checked, v.reason]),
					v.ok ? __("Verified") : __("Integrity failure"));
			}));
	},
};
