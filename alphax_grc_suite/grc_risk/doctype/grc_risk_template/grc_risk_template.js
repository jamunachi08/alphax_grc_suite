frappe.ui.form.on("GRC Risk Template", {
	refresh(frm) {
		if (frm.is_new() || !frm.doc.is_active) return;
		frm.add_custom_button(__("Create Risk from This"), () => {
			const d = new frappe.ui.Dialog({
				title: __("New risk from library"),
				fields: [
					{ fieldname: "risk_owner", label: __("Risk Owner"), fieldtype: "Link", options: "User", reqd: 1, default: frappe.session.user },
					{ fieldname: "department", label: __("Department"), fieldtype: "Link", options: "Department" },
				],
				primary_action_label: __("Create"),
				primary_action(v) {
					frm.call("create_risk", v).then((r) => { d.hide(); frappe.set_route("Form", "GRC Risk", r.message); });
				},
			});
			d.show();
		}).addClass("btn-primary");
	},
});
