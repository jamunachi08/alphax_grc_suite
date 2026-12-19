frappe.ui.form.on("GRC Regulatory Change", {
	refresh(frm) {
		if (!frm.is_new() && frappe.model.can_create("GRC Insight Post"))
			frm.add_custom_button(__("Create Insight Post"), () =>
				frappe.call("alphax_grc_suite.api.insights.from_regulatory_change", { name: frm.doc.name })
					.then((r) => frappe.set_route("Form", "GRC Insight Post", r.message)), __("Actions"));
		if (frm.is_new()) return;
		if (frappe.model.can_create("GRC Compliance Requirement"))
			frm.add_custom_button(__("Create Compliance Requirement"), () =>
				frappe.call("alphax_grc_suite.api.rcm.from_regulatory_change", { name: frm.doc.name })
					.then((r) => frappe.set_route("Form", "GRC Compliance Requirement", r.message)), __("Actions"));
		frm.add_custom_button(__("Create Actions from Impacts"), () => frm.call("create_actions").then((r) => { frappe.msgprint(__("{0} action(s) created.", [r.message])); frm.reload_doc(); }));
		alphax_grc.ai.add(frm, "Assess Impact", "regulatory_change_impact", {
			apply: (data, f) => {
				if (data.impact_level) f.set_value("impact_level", data.impact_level);
				f.set_value("assessment_notes", data.assessment || "");
				(data.impacts || []).forEach((i) => f.add_child("impacts", { impact_type: i.impact_type || "Control", control: i.control || null, description: i.description }));
				f.refresh_field("impacts");
			},
		});
	},
});
