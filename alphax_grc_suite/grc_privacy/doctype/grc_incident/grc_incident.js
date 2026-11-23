frappe.ui.form.on("GRC Incident", {
	refresh(frm) {
		if (frm.doc.notify_deadline && !frm.doc.sdaia_notified_on) {
			const hrs = (moment(frm.doc.notify_deadline) - moment()) / 36e5;
			frm.dashboard.set_headline_alert(hrs < 0
				? __("SDAIA notification deadline passed {0} hours ago", [Math.abs(hrs).toFixed(1)])
				: __("{0} hours left to notify SDAIA (deadline {1})", [hrs.toFixed(1), frappe.datetime.str_to_user(frm.doc.notify_deadline)]),
				hrs < 0 ? "red" : hrs < 24 ? "orange" : "blue");
		}
		if (!frm.is_new()) {
			frm.add_custom_button(__("Corrective Action"), () => frappe.new_doc("GRC Action", { reference_doctype: frm.doctype, reference_name: frm.doc.name, title: __("Follow-up: {0}", [frm.doc.title]).slice(0, 140) }), __("Create"));
			frm.add_custom_button(__("Finding"), () => frappe.new_doc("GRC Finding", { source_type: "Incident", source_doctype: frm.doctype, source_name: frm.doc.name, title: frm.doc.title, severity: frm.doc.severity }), __("Create"));
		}
	},
});
