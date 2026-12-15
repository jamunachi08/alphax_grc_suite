frappe.ui.form.on("GRC Self Assessment Response", {
	refresh(frm) {
		if (frm.doc.status === "Draft" && frm.doc.respondent === frappe.session.user)
			frm.add_custom_button(__("Submit Answers"), () => { frm.set_value("status", "Submitted"); frm.save(); }).addClass("btn-primary");
		frm.set_df_property("answers", "cannot_add_rows", 1);
	},
});
