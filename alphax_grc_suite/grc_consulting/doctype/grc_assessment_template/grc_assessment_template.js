frappe.ui.form.on('GRC Assessment Template', {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__('Start questionnaire run'), () => {
			frappe.prompt([
				{ fieldname: 'client', label: __('Client'), fieldtype: 'Link', options: 'GRC Client Profile' },
				{ fieldname: 'customer_name', label: __('Customer Name'), fieldtype: 'Data', depends_on: 'eval:!doc.client' },
			], (v) => frappe.call('alphax_grc_suite.consulting.client_actions.start_assessment_run', { template: frm.doc.name, client: v.client, customer_name: v.customer_name })
				.then((r) => frappe.set_route('Form', 'GRC Assessment Run', r.message)), __('Start questionnaire run'), __('Start'));
		}).addClass('btn-primary');
	},
});
