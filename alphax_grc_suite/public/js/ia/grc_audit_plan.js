frappe.ui.form.on("GRC Audit Plan", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (["Draft", "Under CAE Review"].includes(frm.doc.status))
			frm.add_custom_button(__("Generate from Audit Universe"), () =>
				alphax_grc.call("alphax_grc_suite.internal_audit.planning.generate_items", { plan: frm.doc.name })
					.then((m) => { frappe.msgprint(__("{0} item(s) added. High/critical entities not planned: {1}. Utilisation {2}%.", [m.added, m.high_risk_uncovered, m.utilisation_pct])); frm.reload_doc(); }),
				__("Plan"));
		frm.add_custom_button(__("Add Ad Hoc Audit"), () =>
			frappe.prompt([
				{ fieldname: "auditable_entity", fieldtype: "Link", options: "GRC Auditable Entity", label: __("Auditable Entity"), reqd: 1 },
				{ fieldname: "trigger", fieldtype: "Select", label: __("Trigger"), options: "Risk Event\nManagement Request\nAudit Committee Request\nRegulator\nMonitoring Alert\nOther", reqd: 1 },
				{ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 },
				{ fieldname: "significant", fieldtype: "Check", label: __("Significant change (needs committee approval)") },
			], (v) => alphax_grc.call("alphax_grc_suite.internal_audit.planning.add_ad_hoc", { plan: frm.doc.name, ...v }, __("Added")).then(() => frm.reload_doc()),
			__("Emerging risk / ad hoc audit")), __("Plan"));
		if (["Approved", "In Execution"].includes(frm.doc.status))
			frm.add_custom_button(__("Create Engagement for Selected Row"), () => {
				const rows = frm.fields_dict.items.grid.get_selected_children();
				if (!rows.length) return frappe.msgprint(__("Select a plan row first."));
				alphax_grc.call("alphax_grc_suite.internal_audit.planning.create_engagement", { plan: frm.doc.name, row: rows[0].name })
					.then((name) => frappe.set_route("Form", "GRC Audit Engagement", name));
			}, __("Plan"));
		frm.add_custom_button(__("Annual Audit Calendar"), () => frappe.set_route("grc-audit-calendar"), __("Plan"));
		if (["Approved", "In Execution", "Closed"].includes(frm.doc.status))
			frm.add_custom_button(__("Roll forward to next year"), () =>
				frappe.call("alphax_grc_suite.api.dashboards.roll_forward_plan", { audit_plan: frm.doc.name })
					.then((r) => frappe.set_route("Form", "GRC Audit Plan", r.message)), __("Plan"));
		alphax_grc.ai.add(frm, "Plan Rationale", "plan_proposal");
	},
});
