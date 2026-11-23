frappe.ui.form.on("GRC Evidence", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Run Pre-Review"), () => frappe.call("alphax_grc_suite.api.evidence_review.run_pre_review", { name: frm.doc.name })
			.then(() => frm.reload_doc()));
		const c = { "No Gaps": "green", "Gaps Found": "orange", Error: "red" }[frm.doc.ai_review_status];
		if (c) frm.dashboard.add_indicator(__("Pre-review: {0}", [__(frm.doc.ai_review_status)]), c);
		if (frm.doc.duplicate_of) frm.dashboard.set_headline_alert(__("This file was already filed as {0}.", [frm.doc.duplicate_of]), "orange");
	},
});
