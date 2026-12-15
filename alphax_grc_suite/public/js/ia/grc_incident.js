frappe.ui.form.on("GRC Incident", {
	refresh(frm) {
		if (frm.is_new() || !frm.doc.route_to_internal_audit) return;
		if (frm.doc.resolution_report && !frm.doc.resolution_validated_on)
			frm.add_custom_button(__("Validate Resolution (Internal Audit)"), () =>
				frappe.prompt({ fieldname: "note", fieldtype: "Small Text", label: __("Validation note") }, (v) =>
					alphax_grc.call("alphax_grc_suite.internal_audit.incidents.validate_resolution", { incident: frm.doc.name, note: v.note }, __("Validated")).then(() => frm.reload_doc())));
	},
});
