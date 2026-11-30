frappe.ui.form.on("GRC Risk", {
	refresh(frm) {
		const colors = { Low: "green", Medium: "yellow", High: "orange", Critical: "red" };
		if (frm.doc.inherent_score) frm.dashboard.add_indicator(__("Inherent {0} ({1})", [frm.doc.inherent_score, __(frm.doc.inherent_rating)]), colors[frm.doc.inherent_rating]);
		if (frm.doc.residual_score) frm.dashboard.add_indicator(__("Residual {0} ({1})", [frm.doc.residual_score, __(frm.doc.residual_rating)]), colors[frm.doc.residual_rating]);
		if (frm.doc.residual_score) frm.dashboard.add_indicator(frm.doc.within_appetite ? __("Within appetite") : __("Above appetite"), frm.doc.within_appetite ? "green" : "red");
		if (frm.doc.above_tolerance) frm.dashboard.add_indicator(__("Above tolerance ({0})", [frm.doc.tolerance_threshold]), "red");
		if (frm.is_new()) {
			frm.add_custom_button(__("Fill from Risk Library"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Risk library"),
					fields: [{ fieldname: "template", label: __("Library Risk"), fieldtype: "Link", options: "GRC Risk Template", reqd: 1,
						get_query: () => ({ filters: { is_active: 1 } }) }],
					primary_action_label: __("Use"),
					primary_action(v) {
						frappe.db.get_doc("GRC Risk Template", v.template).then((t) => {
							const set = { title: t.template_name, title_ar: t.template_name_ar, category: t.category, cause: t.cause, event: t.event,
								consequence: t.consequence, inherent_likelihood: t.typical_likelihood, inherent_impact: t.typical_impact,
								treatment: t.treatment, source_template: t.name };
							Object.entries(set).forEach(([k, val]) => { if (val) frm.set_value(k, val); });
							frm.clear_table("controls");
							(t.suggested_controls || []).forEach((c) => frm.add_child("controls", { control: c.control }));
							frm.refresh_field("controls");
							d.hide();
						});
					},
				});
				d.show();
			}).addClass("btn-primary");
			return;
		}
		frm.add_custom_button(__("Treatment Action"), () => frappe.new_doc("GRC Action", {
			reference_doctype: "GRC Risk", reference_name: frm.doc.name, action_type: "Risk Treatment",
			action_owner: frm.doc.risk_owner, title: __("Treat: {0}", [frm.doc.title]).slice(0, 140) }), __("Create"));
		frm.add_custom_button(__("Risk Acceptance"), () => frappe.new_doc("GRC Risk Acceptance", { risk: frm.doc.name }), __("Create"));
		frm.add_custom_button(__("KRI"), () => frappe.new_doc("GRC KRI", { risk: frm.doc.name, kri_owner: frm.doc.risk_owner }), __("Create"));
		frm.add_custom_button(__("Actions"), () => frappe.set_route("List", "GRC Action", { reference_doctype: "GRC Risk", reference_name: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Mark Reviewed"), () => frm.call("mark_reviewed").then(() => frm.reload_doc()));
		frm.add_custom_button(__("Suggest Controls"), () => frm.call("suggest_controls").then((r) => {
			const rows = r.message || [];
			if (!rows.length) return frappe.msgprint(__("No suggestions yet: link threats and build more risks to learn from."));
			const d = new frappe.ui.Dialog({
				title: __("Controls used against the same threats"),
				fields: [{ fieldname: "pick", fieldtype: "MultiCheck", options: rows.map((x) => ({
					label: `${x.control} · ${x.title} (${x.control_type}, ${x.effectiveness_pct || 0}%) — ${__("used {0}x", [x.uses])}`, value: x.control })) }],
				primary_action_label: __("Add"),
				primary_action(v) { (v.pick || []).forEach((c) => frm.add_child("controls", { control: c })); frm.refresh_field("controls"); d.hide(); frm.save(); },
			});
			d.show();
		}), __("Actions"));
	},
});
