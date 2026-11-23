frappe.ui.form.on("GRC Audit Engagement", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Finding"), () => frappe.new_doc("GRC Finding", { source_type: "Audit", source_doctype: frm.doctype,
			source_name: frm.doc.name, framework: frm.doc.framework, department: frm.doc.auditee_department }), __("Create"));
		frm.add_custom_button(__("Evidence Request (PBC)"), () => frappe.new_doc("GRC Evidence Request", { engagement: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Control Test"), () => frappe.new_doc("GRC Control Test", { engagement: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("Findings"), () => frappe.set_route("List", "GRC Finding", { source_doctype: frm.doctype, source_name: frm.doc.name }), __("View"));
	},
});
