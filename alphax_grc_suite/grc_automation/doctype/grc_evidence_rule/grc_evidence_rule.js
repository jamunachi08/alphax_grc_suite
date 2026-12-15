frappe.ui.form.on('GRC Evidence Rule', {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__('Evaluate now'), () =>
			frappe.call({ method: 'alphax_grc_suite.grc_automation.doctype.grc_evidence_rule.grc_evidence_rule.evaluate_rule',
				args: { rule_name: frm.doc.name }, freeze: true }).then((r) => {
				frm.reload_doc();
				if (r.message) frappe.set_route('Form', 'GRC Evidence Rule Evaluation', r.message);
			})).addClass('btn-primary');
		frm.add_custom_button(__('Continuous Monitoring'), () => frappe.set_route('query-report', 'GRC Continuous Monitoring'));
	},
});
