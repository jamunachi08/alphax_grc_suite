frappe.ui.form.on("GRC Recurring Obligation", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Mark Done"), () => frappe.prompt({ fieldname: "completed_on", fieldtype: "Date", label: __("Completed On"), default: frappe.datetime.get_today() },
			(v) => frm.call("mark_done", v).then(() => frm.reload_doc()), __("Complete obligation"))).addClass("btn-primary");
		frm.add_custom_button(__("Compliance Calendar"), () => frappe.set_route("query-report", "GRC Compliance Calendar"));
	},
});
