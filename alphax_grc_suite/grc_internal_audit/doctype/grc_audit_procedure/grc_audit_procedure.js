frappe.ui.form.on("GRC Audit Procedure", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Calculate Sample Size"), () =>
			frm.save().then(() => alphax_grc.call("alphax_grc_suite.internal_audit.sampling.calculate", { procedure: frm.doc.name })
				.then((m) => { frappe.msgprint(m.basis, __("Sample size: {0}", [m.sample_size])); frm.reload_doc(); })), __("Testing"));
		frm.add_custom_button(frm.doc.workpaper ? __("Open Workpaper") : __("Create Workpaper"), () =>
			alphax_grc.call("alphax_grc_suite.internal_audit.workpaper.from_procedure", { procedure: frm.doc.name })
				.then((wp) => frappe.set_route("Form", "GRC Audit Workpaper", wp)), __("Testing"));
		if (frm.doc.control && !frm.doc.control_test)
			frm.add_custom_button(__("Create Control Test (sample draw)"), () => frm.call("create_control_test").then((r) => frappe.set_route("Form", "GRC Control Test", r.message)), __("Testing"));
		if (!frm.doc.analytic)
			frm.add_custom_button(__("New Data Analytic"), () => frappe.new_doc("GRC Audit Analytic", { engagement: frm.doc.engagement, procedure: frm.doc.name, title: frm.doc.title }), __("Testing"));
		if (!frm.doc.finding && (["Effective with Exceptions", "Ineffective"].includes(frm.doc.result) || ["Inadequate", "Partially Adequate"].includes(frm.doc.design_conclusion)))
			frm.add_custom_button(__("Raise Finding"), () => frappe.new_doc("GRC Finding", {
				title: frm.doc.title, source_type: "Audit", source_doctype: "GRC Audit Engagement", source_name: frm.doc.engagement,
				engagement: frm.doc.engagement, procedure: frm.doc.name, workpaper: frm.doc.workpaper, control: frm.doc.control, risk: frm.doc.risk,
			}), __("Testing"));
		alphax_grc.ai.add(frm, "Derive Test Steps", "test_procedure", { apply: alphax_grc.ai.set_fields({ steps: "steps", attributes: "attributes" }) });
		alphax_grc.ai.add(frm, "Review Control Design", "control_design_review", {
			apply: (data, f) => {
				if (data.design_conclusion) f.set_value("design_conclusion", data.design_conclusion);
				f.set_value("result_note", [data.rationale, ...(data.gaps || []).map((g) => "- " + g)].filter(Boolean).join("\n"));
			},
		});
		alphax_grc.ai.add(frm, "Draft Observation", "finding_draft", {
			apply: (data, f) => frappe.new_doc("GRC Finding", {
				title: data.title, condition: data.condition, criteria: data.criteria, cause: data.cause, effect: data.effect,
				recommendation: data.recommendation, severity: data.severity, root_cause_category: data.root_cause_category, theme: data.theme,
				source_type: "Audit", source_doctype: "GRC Audit Engagement", source_name: f.doc.engagement, engagement: f.doc.engagement,
				procedure: f.doc.name, workpaper: f.doc.workpaper, control: f.doc.control, risk: f.doc.risk, is_draft_observation: 1,
			}),
		});
	},
});
