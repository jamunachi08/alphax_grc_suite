frappe.ui.form.on("GRC AI Suggestion", {
	refresh(frm) {
		if (["Pending", "Applied Automatically"].includes(frm.doc.status))
			frm.add_custom_button(__("Review"), () => axg.ai_auto.review(frm.doc.name, () => frm.reload_doc())).addClass("btn-primary");
		if (frm.doc.reference_name)
			frm.add_custom_button(__("Open record"), () => frappe.set_route("Form", frm.doc.reference_doctype, frm.doc.reference_name));
	},
});
