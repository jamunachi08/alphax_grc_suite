frappe.ui.form.on("GRC Audit Plan", {
	refresh(frm) {
		if (!frm.is_new()) frm.add_custom_button(__("Create Engagements"), () => frm.call("create_engagements").then((r) => {
			frappe.show_alert(__("{0} engagements created", [r.message])); frm.reload_doc(); }));
	},
});
