frappe.ui.form.on("GRC AI Automation", {
	refresh(frm) {
		frm.add_custom_button(__("AI Automation Centre"), () => frappe.set_route("grc-ai-automation-centre"));
		if (frm.is_new()) return;
		if (frm.doc.paused)
			frm.add_custom_button(__("Resume"), () => frappe.xcall("alphax_grc_suite.ai.automation.resume", { automation: frm.doc.name }).then(() => frm.reload_doc()));
		frm.add_custom_button(__("Run now"), () => {
			const go = (name) => frappe.call({ method: "alphax_grc_suite.ai.automation.run", args: { automation: frm.doc.name, doctype: frm.doc.reference_doctype || null,
				name: name || null, force: 1 }, freeze: true, freeze_message: __("Running...") }).then((r) => {
				if (r.message) frappe.set_route("Form", "GRC AI Suggestion", r.message);
				else frappe.msgprint(__("The AI had nothing to suggest for this record."));
			});
			if (!frm.doc.reference_doctype) return go(null);
			frappe.prompt({ fieldtype: "Link", options: frm.doc.reference_doctype, fieldname: "name", label: __(frm.doc.reference_doctype), reqd: 1 }, (v) => go(v.name), __("Run on which record?"));
		});
		frm.add_custom_button(__("Suggestions"), () => frappe.set_route("List", "GRC AI Suggestion", { automation: frm.doc.name }));
		if (frm.doc.paused) frm.dashboard.set_headline_alert(`<span class="indicator red">${frappe.utils.escape_html(frm.doc.paused_reason || __("Paused"))}</span>`);
	},
});
