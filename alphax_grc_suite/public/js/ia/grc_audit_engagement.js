frappe.ui.form.on("GRC Audit Engagement", {
	refresh(frm) {
		if (frm.is_new()) return;
		const E = "alphax_grc_suite.internal_audit.engagement.";
		if (frm.doc.status === "Planning") {
			frappe.xcall(E + "get_readiness", { engagement: frm.doc.name }).then((checks) => {
				const html = checks.map((c) => `<div>${c.ok ? "✅" : "⬜"} ${frappe.utils.escape_html(c.label)}</div>`).join("");
				frm.dashboard.set_headline(`<div><b>${__("Launch checkpoint")}</b>${html}</div>`);
			});
			frm.add_custom_button(__("Build Work Programme"), () =>
				alphax_grc.call(E + "build_work_programme", { engagement: frm.doc.name })
					.then((m) => { frappe.msgprint(__("{0} procedure(s) and {1} evidence request(s) created.", [m.procedures, m.evidence_requests])); frm.reload_doc(); }), __("Engagement"));
			frm.add_custom_button(__("CAE: Approve for Launch"), () => alphax_grc.call(E + "approve_launch", { engagement: frm.doc.name }, __("Approved")).then(() => frm.reload_doc()), __("Engagement"));
			frm.add_custom_button(__("Launch Engagement"), () => alphax_grc.call(E + "launch", { engagement: frm.doc.name }, __("Fieldwork started")).then(() => frm.reload_doc()), __("Engagement"));
		}
		frm.add_custom_button(__("Work Programme"), () => frappe.set_route("List", "GRC Audit Procedure", { engagement: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Workpapers"), () => frappe.set_route("List", "GRC Audit Workpaper", { engagement: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Evidence Requests"), () => frappe.set_route("List", "GRC Evidence Request", { engagement: frm.doc.name }), __("View"));
		if (["Fieldwork", "Reporting"].includes(frm.doc.status) && !frm.doc.audit_report)
			frm.add_custom_button(__("New Audit Report"), () => frappe.new_doc("GRC Audit Report", { engagement: frm.doc.name, title: frm.doc.title }), __("Engagement"));
		frm.add_custom_button(__("QA Review"), () => frappe.new_doc("GRC QA Review", { engagement: frm.doc.name, review_type: frm.doc.audit_report ? "Engagement Review - Post-issue" : "Engagement Review - Pre-issue" }), __("Engagement"));
		alphax_grc.ai.add(frm, "Draft Objectives, Scope and Criteria", "engagement_setup", {
			apply: alphax_grc.ai.set_fields({ objectives: "objectives", scope: "scope", criteria: "criteria", out_of_scope: "out_of_scope", engagement_risks: "engagement_risks" }),
		});
		alphax_grc.ai.add(frm, "Draft Scoping Memo", "scoping_memo", { apply: alphax_grc.ai.set_fields({ scoping_memo: "scoping_memo_html" }), ask_lang: 1 });
		alphax_grc.ai.add(frm, "Draft Engagement Letter", "engagement_letter", { apply: alphax_grc.ai.set_fields({ engagement_letter: "engagement_letter_html" }), ask_lang: 1 });
	},
});
