frappe.ui.form.on("GRC Trust Center Settings", {
	refresh(frm) {
		if (frm.doc.enabled) {
			frm.add_custom_button(__("Open Trust Center"), () => window.open("/trust"));
			frm.add_custom_button(__("Arabic Version"), () => window.open("/trust?lang=ar"));
		}
	},
});
