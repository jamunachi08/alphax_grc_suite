frappe.ui.form.on("GRC Finding", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Corrective Action"), () => {
			const d = new frappe.ui.Dialog({
				title: __("New corrective action"),
				fields: [
					{ fieldname: "title", fieldtype: "Data", label: __("Action"), reqd: 1 },
					{ fieldname: "action_owner", fieldtype: "Link", options: "User", label: __("Owner"), reqd: 1, default: frm.doc.finding_owner },
					{ fieldname: "due_date", fieldtype: "Date", label: __("Due"), default: frm.doc.due_date },
					{ fieldname: "description", fieldtype: "Small Text", label: __("Description") },
				],
				primary_action_label: __("Create"),
				primary_action(v) { frm.call("create_action", v).then(() => { d.hide(); frm.reload_doc(); }); },
			});
			d.show();
		}, __("Create"));
		frm.add_custom_button(__("Actions"), () => frappe.set_route("List", "GRC Action", { reference_doctype: "GRC Finding", reference_name: frm.doc.name }), __("View"));
		if (frm.doc.priority_band) frm.dashboard.add_indicator(__("Priority {0} · {1}", [frm.doc.priority_score, __(frm.doc.priority_band)]),
			{ Immediate: "red", High: "orange", Planned: "yellow", Monitor: "gray" }[frm.doc.priority_band]);
		frm.add_custom_button(__("Request Exception"), () => frappe.new_doc("GRC Exception", { finding: frm.doc.name, control: frm.doc.control, title: frm.doc.title }), __("Create"));
		if (frm.doc.is_overdue) frm.dashboard.set_headline_alert(__("Overdue since {0}", [frappe.datetime.str_to_user(frm.doc.due_date)]), "red");
	},
});
