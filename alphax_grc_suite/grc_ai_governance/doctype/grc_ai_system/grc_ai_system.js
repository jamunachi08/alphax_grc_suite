frappe.ui.form.on("GRC AI System", {
	refresh(frm) {
		if (frm.doc.risk_class) frm.dashboard.add_indicator(__("Risk class: {0}", [__(frm.doc.risk_class)]),
			{ Minimal: "green", Limited: "blue", High: "orange", Prohibited: "red" }[frm.doc.risk_class]);
		if (frm.is_new()) return;
		frm.add_custom_button(__("Reload Obligations"), () => frm.call("load_obligations", { replace: 0 }).then(() => frm.save()));
		frm.add_custom_button(__("Evaluation"), () => frappe.new_doc("GRC AI Evaluation", { ai_system: frm.doc.name }), __("Create"));
	},
});
