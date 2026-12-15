frappe.ui.form.on("GRC Audit Workpaper", {
	refresh(frm) {
		if (frm.is_new()) return;
		const W = "alphax_grc_suite.internal_audit.workpaper.";
		if (frm.doc.status === "Signed Off") {
			frm.disable_form();
			frm.set_intro(__("Signed off by {0} on {1}. Locked.", [frm.doc.signed_off_by, frm.doc.signed_off_on]), "green");
			frm.add_custom_button(__("Reopen"), () => frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 },
				(v) => alphax_grc.call(W + "reopen", { workpaper: frm.doc.name, reason: v.reason }).then(() => frm.reload_doc())));
			return;
		}
		if (frm.doc.qa_gaps) frm.set_intro(__("Completeness {0}% - missing: {1}", [frm.doc.qa_completeness, frm.doc.qa_gaps]), "orange");
		if (frm.doc.status === "Draft" || frm.doc.status === "Review Notes Raised")
			frm.add_custom_button(__("Submit for Review"), () => alphax_grc.call(W + "submit_for_review", { workpaper: frm.doc.name }).then(() => frm.reload_doc()));
		if (["Ready for Review", "Review Notes Raised"].includes(frm.doc.status))
			frm.add_custom_button(__("Sign Off"), () => alphax_grc.call(W + "sign_off", { workpaper: frm.doc.name }, __("Signed off")).then(() => frm.reload_doc())).addClass("btn-primary");
		alphax_grc.ai.add(frm, "QA This Workpaper", "workpaper_qa", {
			apply: (data, f) => {
				(data.issues || []).forEach((i) => f.add_child("review_notes", { note: "[AI QA] " + i, note_status: "Open" }));
				f.refresh_field("review_notes");
			},
		});
	},
});
