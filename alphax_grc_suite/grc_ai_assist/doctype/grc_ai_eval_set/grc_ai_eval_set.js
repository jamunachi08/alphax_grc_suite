frappe.ui.form.on("GRC AI Eval Set", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Run evaluation"), () => {
			frappe.prompt([{ fieldtype: "Link", options: "GRC AI Provider", fieldname: "provider", label: __("Provider to test"),
				description: __("Empty = the provider the skill normally uses.") }], (v) =>
				frappe.call({ method: "alphax_grc_suite.ai.evals.start", args: { eval_set: frm.doc.name, provider: v.provider || null },
					freeze: true, freeze_message: __("Starting...") }).then((r) => {
					frappe.show_alert(__("Evaluation {0} started", [r.message]));
					frappe.set_route("Form", "GRC AI Eval Run", r.message);
				}), __("Run evaluation"));
		}).addClass("btn-primary");
		frm.add_custom_button(__("Runs"), () => frappe.set_route("List", "GRC AI Eval Run", { eval_set: frm.doc.name }));
		if (frm.doc.last_run) frm.dashboard.set_headline(`<span class="indicator ${frm.doc.last_passed ? "green" : "red"}">${frm.doc.last_passed
			? __("Last run passed with {0}%", [frm.doc.last_score]) : __("Last run failed with {0}%", [frm.doc.last_score])}${frm.doc.last_provider ? " · " + frappe.utils.escape_html(frm.doc.last_provider) : ""}</span>`);
	},
});
