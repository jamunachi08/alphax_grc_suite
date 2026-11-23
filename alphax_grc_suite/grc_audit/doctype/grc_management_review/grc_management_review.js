frappe.ui.form.on("GRC Management Review", {
	refresh(frm) {
		const html = frm.doc.__onload && frm.doc.__onload.inputs_html;
		frm.get_field("inputs_html").$wrapper.html(html || `<p class="text-muted">${__("Click 'Pull ISMS Inputs' to snapshot the current programme status.")}</p>`);
		if (!frm.is_new()) {
			frm.add_custom_button(__("Pull ISMS Inputs"), () => frm.call("pull_inputs").then(() => frm.reload_doc()));
			frm.add_custom_button(__("Action"), () => frappe.new_doc("GRC Action", { reference_doctype: frm.doctype, reference_name: frm.doc.name, action_type: "Improvement" }), __("Create"));
		}
	},
});
