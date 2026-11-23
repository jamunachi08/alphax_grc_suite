frappe.ui.form.on("GRC Change Assessment", {
	refresh(frm) {
		if (frm.doc.significance) frm.dashboard.add_indicator(__("Significance: {0}", [__(frm.doc.significance)]),
			{ Routine: "green", Adaptive: "blue", Significant: "red" }[frm.doc.significance]);
		if (frm.doc.privacy_review_needed) frm.dashboard.set_headline_alert(__("Privacy review needed: update the RoPA and consider an impact assessment."), "orange");
		if (!frm.is_new() && frm.doc.impacted_controls) frm.add_custom_button(__("Create Reassessment Actions"), () =>
			frm.call("create_reassessment_actions").then((r) => frappe.show_alert(__("{0} actions created", [r.message]))));
	},
});
