frappe.ui.form.on("GRC Training Course", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Assign"), () => frappe.prompt({ fieldname: "role", fieldtype: "Link", options: "Role",
			label: __("Only users with role (blank = all staff)") }, (v) => frm.call("assign_to_staff", v).then((r) =>
				frappe.show_alert(__("{0} assignments created", [r.message])))));
		frm.add_custom_button(__("Records"), () => frappe.set_route("List", "GRC Training Record", { course: frm.doc.name }));
	},
});
