frappe.ui.form.on("GRC Assessment", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Load Requirements"), () => frm.call("load_requirements", { prefill: 1 }).then((r) => {
			frappe.show_alert(__("{0} requirements added", [r.message])); frm.reload_doc(); }), __("Actions"));
		frm.add_custom_button(__("Refresh Controls & Evidence"), () => frm.call("refresh_context").then(() => frm.reload_doc()), __("Actions"));
		frm.add_custom_button(__("Generate Findings for Gaps"), () => frappe.confirm(__("Create a finding for every Not/Partially Implemented requirement without one?"),
			() => frm.call("generate_findings").then((r) => { frappe.show_alert(__("{0} findings created", [r.message])); frm.reload_doc(); })), __("Actions"));
		frm.add_custom_button(__("Assign Requirements"), () => alphax_grc_assign_dialog(frm), __("Actions"));
		frm.add_custom_button(__("Project onto Another Framework"), () => frappe.set_route("List", "GRC Requirement Mapping Set", { source_framework: frm.doc.framework }), __("View"));
		frm.add_custom_button(__("Statement of Applicability"), () => frappe.set_route("query-report", "GRC Statement of Applicability", { assessment: frm.doc.name }), __("View"));
		const p = frm.doc.compliance_pct || 0;
		frm.dashboard.add_indicator(__("Compliance {0}%", [p]), p >= 80 ? "green" : p >= 50 ? "orange" : "red");
		if (frm.doc.not_assessed) frm.dashboard.add_indicator(__("{0} not assessed", [frm.doc.not_assessed]), "gray");
	},
});

function alphax_grc_assign_dialog(frm) {
	frappe.call("alphax_grc_suite.api.assignments.domains", { assessment: frm.doc.name }).then((r) => {
		const doms = r.message || [];
		const opts = [{ value: "*", label: __("All requirements") }].concat(doms.map((d) => ({ value: d.domain, label: `${d.label} (${d.assigned}/${d.items})` })));
		const d = new frappe.ui.Dialog({
			title: __("Assign Requirements"),
			fields: [
				{ fieldname: "domain", fieldtype: "Select", label: __("Domain"), options: opts, reqd: 1, default: "*" },
				{ fieldname: "user", fieldtype: "Link", options: "User", label: __("Assign To"), reqd: 1,
					get_query: () => ({ filters: { enabled: 1, user_type: "System User" } }) },
				{ fieldname: "answer_due", fieldtype: "Date", label: __("Answer Due"), default: frm.doc.end_date },
				{ fieldname: "only_unassigned", fieldtype: "Check", label: __("Only items not assigned yet"), default: 1 },
				{ fieldname: "notify", fieldtype: "Check", label: __("Notify the assignee"), default: 1 },
			],
			primary_action_label: __("Assign"),
			primary_action(v) {
				d.hide();
				frappe.call("alphax_grc_suite.api.assignments.assign_domain", Object.assign({ assessment: frm.doc.name }, v)).then((x) => {
					frappe.show_alert({ message: __("{0} requirement(s) assigned", [x.message]), indicator: "green" });
					frm.reload_doc();
				});
			},
		});
		d.show();
	});
}
