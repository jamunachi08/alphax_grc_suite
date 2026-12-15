frappe.ui.form.on("GRC Audit Committee Meeting", {
	refresh(frm) {
		if (frm.is_new()) return;
		const C = "alphax_grc_suite.internal_audit.committee.";
		if (["Planned", "Pack in Preparation"].includes(frm.doc.status)) {
			frm.add_custom_button(__("Build Pack from Live Data"), () => alphax_grc.call(C + "build_pack", { meeting: frm.doc.name }, __("Pack built")).then(() => frm.reload_doc()), __("Pack"));
			frm.add_custom_button(__("CAE: Approve Pack"), () => alphax_grc.call(C + "approve_pack", { meeting: frm.doc.name }, __("Pack approved")).then(() => frm.reload_doc()), __("Pack"));
		}
		frm.add_custom_button(__("Create Actions from Decisions"), () => alphax_grc.call(C + "create_actions", { meeting: frm.doc.name }).then((n) => { frappe.msgprint(__("{0} action(s) created in the action tracker.", [n])); frm.reload_doc(); }), __("Minutes"));
		alphax_grc.ai.add(frm, "Draft CAE Narrative", "committee_narrative", { ask_lang: 1, apply: alphax_grc.ai.set_fields({ cae_narrative: "narrative_html" }) });
		alphax_grc.ai.add(frm, "Anticipate Questions", "committee_questions", {
			apply: (data, f) => { (data.questions || []).forEach((q) => f.add_child("questions", q)); f.refresh_field("questions"); },
		});
	},
});
