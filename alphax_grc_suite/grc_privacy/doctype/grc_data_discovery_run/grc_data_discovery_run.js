frappe.ui.form.on("GRC Data Discovery Run", { refresh(frm) {
	frm.add_custom_button(__("Personal Data Fields"), () => frappe.set_route("List", "GRC Personal Data Field"));
} });
