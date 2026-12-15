frappe.ui.form.on('GRC Aramco Certificate', {
	refresh(frm) {
		frm.add_custom_button(__('Aramco CCC'), () => frappe.set_route('grc-aramco-ccc'));
		if (frm.doc.days_to_expiry != null && frm.doc.expiry_date) {
			const d = frm.doc.days_to_expiry;
			frm.dashboard.set_headline_alert(d < 0 ? __('This certificate has expired.') : __('Expires in {0} days.', [d]),
				d < 0 ? 'red' : d <= 90 ? 'orange' : 'blue');
		}
	},
});
