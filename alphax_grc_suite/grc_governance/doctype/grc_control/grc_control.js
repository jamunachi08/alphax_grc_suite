frappe.ui.form.on("GRC Control", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Record Test"), () => frappe.new_doc("GRC Control Test", { control: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Add Evidence"), () => frappe.new_doc("GRC Evidence", { control: frm.doc.name, title: frm.doc.title }), __("Create"));
		frm.add_custom_button(__("Request Evidence"), () => frappe.new_doc("GRC Evidence Request", { control: frm.doc.name, title: __("Evidence for {0}", [frm.doc.title]), assigned_to: frm.doc.control_owner }), __("Create"));
		frm.add_custom_button(__("Evidence"), () => frappe.set_route("List", "GRC Evidence", { control: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Checks"), () => frappe.set_route("List", "GRC Check", { control: frm.doc.name }), __("View"));
		const pct = frm.doc.effectiveness_pct || 0;
		frm.dashboard.add_indicator(__("Effectiveness {0}%", [pct]), pct >= 75 ? "green" : pct >= 40 ? "orange" : "red");
	},
});
