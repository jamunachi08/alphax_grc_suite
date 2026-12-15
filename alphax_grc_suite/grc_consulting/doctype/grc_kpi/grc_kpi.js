frappe.ui.form.on('GRC KPI', {
	refresh(frm) {
		frm.add_custom_button(__('KPI Dashboard'), () => frappe.set_route('grc-kpi-dashboard'));
	},
});
