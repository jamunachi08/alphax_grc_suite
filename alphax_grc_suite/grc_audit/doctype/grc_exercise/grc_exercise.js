frappe.ui.form.on("GRC Exercise", {
	scenario(frm) { if (frm.doc.scenario) frm.set_value("script", ""); },
	refresh(frm) {
		if (!frm.is_new() && (frm.doc.observations || []).length) frm.add_custom_button(__("Raise Findings"), () =>
			frm.call("raise_findings").then((r) => { frappe.show_alert(__("{0} findings raised", [r.message])); frm.reload_doc(); }));
	},
});
