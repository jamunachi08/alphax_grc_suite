frappe.ui.form.on("GRC Self Assessment", {
	refresh(frm) {
		if (frm.is_new() || frm.doc.status === "Closed") return;
		frm.add_custom_button(frm.doc.status === "Draft" ? __("Launch") : __("Send to New Participants"), () =>
			alphax_grc.call("alphax_grc_suite.internal_audit.csa.launch", { campaign: frm.doc.name }).then((n) => { frappe.msgprint(__("{0} questionnaire(s) sent.", [n])); frm.reload_doc(); })).addClass("btn-primary");
		frm.add_custom_button(__("Responses"), () => frappe.set_route("List", "GRC Self Assessment Response", { campaign: frm.doc.name }));
	},
});
