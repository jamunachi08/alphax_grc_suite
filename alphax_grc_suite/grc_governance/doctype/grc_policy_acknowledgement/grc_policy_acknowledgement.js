frappe.ui.form.on("GRC Policy Acknowledgement", {
	refresh(frm) {
		if (frm.doc.status === "Pending" && frm.doc.user === frappe.session.user) {
			frm.add_custom_button(__("Open Policy"), () => frappe.set_route("Form", "GRC Policy", frm.doc.policy));
			frm.add_custom_button(__("I have read and accept this policy"), () =>
				frappe.call("alphax_grc_suite.grc_governance.doctype.grc_policy.grc_policy.acknowledge", { name: frm.doc.name })
					.then(() => frm.reload_doc())).addClass("btn-primary");
		}
	},
});
