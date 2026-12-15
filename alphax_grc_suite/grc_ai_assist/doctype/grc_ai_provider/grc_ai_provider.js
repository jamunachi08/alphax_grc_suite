frappe.ui.form.on("GRC AI Provider", {
	refresh(frm) {
		if (!frm.is_new()) frm.add_custom_button(__("Test Connection"), () =>
			frm.call("test_connection").then((r) => frappe.msgprint(__("Provider replied: {0}", [r.message.reply]))));
	},
});
