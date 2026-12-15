frappe.ui.form.on("GRC QA Review", {
	refresh(frm) {
		if (frm.is_new()) return;
		const Q = "alphax_grc_suite.internal_audit.qa.";
		if (frm.doc.status === "Draft")
			frm.add_custom_button(__("Run Automated Checks"), () => alphax_grc.call(Q + "run_checks", { review: frm.doc.name }).then((m) => { frappe.show_alert(__("Score {0}%, {1} gap(s)", [m.score, m.gaps])); frm.reload_doc(); }));
		if (frm.doc.status === "Completed")
			frm.add_custom_button(__("CAE: Approve Statement"), () => alphax_grc.call(Q + "cae_approve", { review: frm.doc.name }, __("Approved")).then(() => frm.reload_doc())).addClass("btn-primary");
		alphax_grc.ai.add(frm, "Draft Conformance Statement", "gias_commentary", { apply: alphax_grc.ai.set_fields({ conformance_statement: "statement_html" }) });
	},
});
