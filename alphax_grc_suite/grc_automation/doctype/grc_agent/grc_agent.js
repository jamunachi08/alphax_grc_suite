frappe.ui.form.on("GRC Agent", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Run Now"), () => frm.call({ method: "run_now", doc: frm.doc, freeze: true, freeze_message: __("Agent working...") })
			.then((r) => frappe.set_route("Form", "GRC Agent Run", r.message))).addClass("btn-primary");
		frm.add_custom_button(__("Runs"), () => frappe.set_route("List", "GRC Agent Run", { agent: frm.doc.name }), __("View"));
	},
});
