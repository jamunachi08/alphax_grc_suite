frappe.ui.form.on("GRC Asset", {
	refresh(frm) {
		if (frm.doc.residency_issue) frm.dashboard.set_headline_alert(__("Data residency issue: this classification requires in-Kingdom hosting."), "red");
		if (!frm.is_new()) frm.add_custom_button(__("Risks"), () => frappe.set_route("query-report", "GRC Risk Register", { asset: frm.doc.name }));
	},
});
