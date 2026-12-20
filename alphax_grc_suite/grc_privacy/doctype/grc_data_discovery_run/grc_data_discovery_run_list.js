frappe.listview_settings["GRC Data Discovery Run"] = { onload(list) {
	list.page.add_inner_button(__("Scan Now"), () => frappe.call({ method: "alphax_grc_suite.privacy_discovery.run_now", freeze: true,
		freeze_message: __("Scanning record types for personal data...") }).then((r) => frappe.set_route("Form", "GRC Data Discovery Run", r.message)));
} };
