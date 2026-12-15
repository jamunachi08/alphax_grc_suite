frappe.ui.form.on('GRC Project Plan', {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__('Project Gantt'), () => {
			frappe.route_options = { plan: frm.doc.name };
			frappe.set_route('grc-project-gantt');
		});
	},
});
