frappe.ui.form.on("GRC Assessment", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Load Requirements"), () => frm.call("load_requirements", { prefill: 1 }).then((r) => {
			frappe.show_alert(__("{0} requirements added", [r.message])); frm.reload_doc(); }), __("Actions"));
		frm.add_custom_button(__("Refresh Controls & Evidence"), () => frm.call("refresh_context").then(() => frm.reload_doc()), __("Actions"));
		frm.add_custom_button(__("Generate Findings for Gaps"), () => frappe.confirm(__("Create a finding for every Not/Partially Implemented requirement without one?"),
			() => frm.call("generate_findings").then((r) => { frappe.show_alert(__("{0} findings created", [r.message])); frm.reload_doc(); })), __("Actions"));
		frm.add_custom_button(__("Statement of Applicability"), () => frappe.set_route("query-report", "GRC Statement of Applicability", { assessment: frm.doc.name }), __("View"));
		const p = frm.doc.compliance_pct || 0;
		frm.dashboard.add_indicator(__("Compliance {0}%", [p]), p >= 80 ? "green" : p >= 50 ? "orange" : "red");
		if (frm.doc.not_assessed) frm.dashboard.add_indicator(__("{0} not assessed", [frm.doc.not_assessed]), "gray");
	},
});
