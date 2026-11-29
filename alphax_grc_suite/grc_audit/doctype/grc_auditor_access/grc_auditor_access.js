frappe.ui.form.on("GRC Auditor Access", {
	refresh(frm) {
		frm.set_intro(__("The auditor signs in at {0}/audit-portal and sees only this engagement until access expires.", [window.location.origin]), "blue");
	},
});
