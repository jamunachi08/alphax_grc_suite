frappe.ui.form.on("GRC Vendor Assessment", {
	template(frm) {
		if (!frm.doc.template) return;
		frappe.model.with_doc("GRC Questionnaire Template", frm.doc.template, () => {
			const tpl = frappe.get_doc("GRC Questionnaire Template", frm.doc.template);
			frm.clear_table("responses");
			(tpl.questions || []).forEach((q) => frm.add_child("responses", { section: q.section, question: q.question, weight: q.weight }));
			frm.refresh_field("responses");
		});
	},
	refresh(frm) {
		if (frm.doc.score_pct) frm.dashboard.add_indicator(__("Score {0}% · {1} risk", [frm.doc.score_pct, __(frm.doc.result_tier)]),
			{ Low: "green", Medium: "yellow", High: "orange", Critical: "red" }[frm.doc.result_tier]);
	},
});
