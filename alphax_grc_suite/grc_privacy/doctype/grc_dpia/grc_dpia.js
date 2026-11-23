frappe.ui.form.on("GRC DPIA", {
	refresh(frm) {
		const c = { Low: "green", Medium: "yellow", High: "orange", Critical: "red" };
		if (frm.doc.residual_rating) frm.dashboard.add_indicator(__("Residual {0}", [__(frm.doc.residual_rating)]), c[frm.doc.residual_rating]);
		if (frm.doc.prior_consultation_required) frm.dashboard.set_headline_alert(__("High residual risk: consult SDAIA before processing starts."), "orange");
	},
});
