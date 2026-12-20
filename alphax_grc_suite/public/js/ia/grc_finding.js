frappe.ui.form.on("GRC Finding", {
	refresh(frm) {
		if (!frm.doc.is_draft_observation || frm.is_new()) return;
		const auto = (frm.doc.draft_origin || "").startsWith("Automatic");
		frm.dashboard.set_headline(`<span class="indicator orange">${auto
			? __("Draft observation raised automatically from {0} {1}. Check it against the workpapers, confirm it with the auditee, then confirm it here.", [__(frm.doc.source_doctype || ""), frm.doc.source_name || ""])
			: __("Draft observation: confirm with the auditee, then confirm it here.")}</span>`);
		if (!frm.perm[0] || !frm.perm[0].write) return;
		frm.add_custom_button(__("Confirm as Finding"), () => {
			frappe.confirm(__("Confirm this observation? It will appear in the audit report and can get actions."), () =>
				frappe.call("alphax_grc_suite.internal_audit.auto_observe.confirm", { finding: frm.doc.name }).then(() => frm.reload_doc()));
		}).addClass("btn-primary");
		if (["GRC Audit Procedure", "GRC Audit Analytic"].includes(frm.doc.source_doctype))
			frm.add_custom_button(__("Redraft with AI"), () => {
				frappe.confirm(__("AI will rewrite condition, criteria, cause, effect and recommendation. Your edits to those fields will be replaced. Continue?"), () =>
					frappe.call({ method: "alphax_grc_suite.internal_audit.auto_observe.redraft", args: { finding: frm.doc.name }, freeze: true,
						freeze_message: __("Drafting...") }).then(() => frm.reload_doc()));
			});
	},
});
