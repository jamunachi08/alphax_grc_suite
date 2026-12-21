frappe.ui.form.on("GRC AI Provider", {
	refresh(frm) {
		if (!frm.is_new()) frm.add_custom_button(__("Test Connection"), () =>
			frm.call("test_connection").then((r) => frappe.msgprint(__("Provider replied: {0}", [r.message.reply]))));
	},
});

frappe.ui.form.on("GRC AI Provider", {
	refresh(frm) {
		if (frm.is_new()) return;
		frappe.xcall("alphax_grc_suite.ai.breaker.status", { provider: frm.doc.name }).then((r) => {
			if (!r || !r.paused_until) return;
			frm.dashboard.set_headline(`<span class="indicator red">${__("Paused after repeated failures until {0}. Calls go to the next allowed provider.", [frappe.datetime.str_to_user(r.paused_until)])}</span>`);
			frm.add_custom_button(__("Resume now"), () => frappe.xcall("alphax_grc_suite.ai.breaker.reset_pause", { provider: frm.doc.name }).then(() => frm.reload_doc()));
		});
		frm.add_custom_button(__("Run a test set"), () => {
			frappe.prompt({ fieldtype: "Link", options: "GRC AI Eval Set", fieldname: "set", label: __("Test set"), reqd: 1 }, (v) =>
				frappe.xcall("alphax_grc_suite.ai.evals.start", { eval_set: v.set, provider: frm.doc.name }).then((run) => frappe.set_route("Form", "GRC AI Eval Run", run)));
		}, __("AI"));
	},
});
