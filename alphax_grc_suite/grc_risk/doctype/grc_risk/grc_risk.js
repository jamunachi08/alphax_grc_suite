frappe.ui.form.on("GRC Risk", {
	refresh(frm) {
		const colors = { Low: "green", Medium: "yellow", High: "orange", Critical: "red" };
		if (frm.doc.inherent_score) frm.dashboard.add_indicator(__("Inherent {0} ({1})", [frm.doc.inherent_score, __(frm.doc.inherent_rating)]), colors[frm.doc.inherent_rating]);
		if (frm.doc.residual_score) frm.dashboard.add_indicator(__("Residual {0} ({1})", [frm.doc.residual_score, __(frm.doc.residual_rating)]), colors[frm.doc.residual_rating]);
		if (frm.doc.residual_score) frm.dashboard.add_indicator(frm.doc.within_appetite ? __("Within appetite") : __("Above appetite"), frm.doc.within_appetite ? "green" : "red");
		if (frm.is_new()) return;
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
