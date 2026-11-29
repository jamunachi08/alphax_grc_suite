frappe.ui.form.on("GRC Continuity Plan", {
	refresh(frm) {
		if (frm.doc.last_test_result) frm.dashboard.add_indicator(__("Last test: {0}", [__(frm.doc.last_test_result)]),
			{ Pass: "green", Partial: "orange", Fail: "red" }[frm.doc.last_test_result]);
		if (!frm.is_new()) frm.add_custom_button(__("Record DR Test"), () => frappe.new_doc("GRC DR Test", { plan: frm.doc.name }));
	},
});
