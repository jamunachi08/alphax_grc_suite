// Copyright (c) 2026, Neotec Integrated Solutions
frappe.ui.form.on("GRC Settings", {
	refresh(frm) {
		if (!frappe.user.has_role(["GRC Manager", "System Manager"])) return;
		frm.add_custom_button(__("Load Sector Demo Data"), () => axg.demo_dialog("load"), __("Demo Data"));
		frm.add_custom_button(__("Remove Sector Demo Data"), () => axg.demo_dialog("remove"), __("Demo Data"));
		frm.add_custom_button(__("Loaded Packs"), () => frappe.set_route("List", "GRC Demo Dataset"), __("Demo Data"));
		frm.add_custom_button(__("Sync Now"), () =>
			frappe.call("alphax_grc_suite.api.threat_intel.sync_now").then((r) => frappe.show_alert({ message: r.message, indicator: "blue" })),
			__("Threat Intelligence"));
		frm.add_custom_button(__("Import KEV File (offline)"), () => new frappe.ui.FileUploader({
			restrictions: { allowed_file_types: [".json"] },
			on_success: (file) => frappe.call({ method: "alphax_grc_suite.api.threat_intel.import_kev_file", args: { file_url: file.file_url }, freeze: true })
				.then((r) => { frappe.msgprint(r.message); frm.reload_doc(); }),
		}), __("Threat Intelligence"));
		frm.add_custom_button(__("Load ATT&CK Catalogue"), () => frappe.call({ method: "alphax_grc_suite.api.threat_intel.load_attack",
			args: { online: 0 }, freeze: true }).then((r) => frappe.msgprint(r.message.summary)), __("Threat Intelligence"));
	},
});
