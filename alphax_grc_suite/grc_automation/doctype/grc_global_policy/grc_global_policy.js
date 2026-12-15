frappe.ui.form.on('GRC Global Policy', {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__('Adopt for client'), () => {
			frappe.prompt({ fieldname: 'client', label: __('Client'), fieldtype: 'Link', options: 'GRC Client Profile',
				description: __('Leave empty to adopt it for your own organisation.') }, (v) =>
				frappe.call('alphax_grc_suite.consulting.client_actions.adopt_policy_library', { client: v.client, policies: [frm.doc.name] }).then((r) => {
					const m = r.message || {}, name = (m.created || [])[0] || (m.existing || [])[0];
					if (name) frappe.set_route('Form', 'GRC Policy', name);
				}), __('Adopt for client'), __('Adopt'));
		});
	},
});
