// Copyright (c) 2026, Neotec Integrated Solutions
frappe.ui.form.on("GRC Journey Template", {
	refresh(frm) {
		if (frm.is_new() || !frm.doc.enabled) return;
		frm.add_custom_button(__("Start Journey"), () => {
			const d = new frappe.ui.Dialog({
				title: __("Start Journey"),
				fields: [
					{ fieldname: "title", fieldtype: "Data", label: __("Title"), reqd: 1, default: frm.doc.template_name },
					{ fieldname: "company", fieldtype: "Link", options: "Company", label: __("Company"), default: frappe.defaults.get_user_default("Company") },
					{ fieldname: "client", fieldtype: "Link", options: "GRC Client Profile", label: __("Client") },
					{ fieldname: "journey_owner", fieldtype: "Link", options: "User", label: __("Owner"), default: frappe.session.user },
				],
				primary_action_label: __("Start"),
				primary_action(v) {
					d.hide();
					frappe.db.insert(Object.assign({ doctype: "GRC Journey", template: frm.doc.name }, v)).then((doc) => frappe.set_route("Form", "GRC Journey", doc.name));
				},
			});
			d.show();
		}).addClass("btn-primary");
	},
});
