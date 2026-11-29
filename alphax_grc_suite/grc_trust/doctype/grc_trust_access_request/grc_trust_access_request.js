frappe.ui.form.on("GRC Trust Access Request", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.status === "Pending") {
			frm.add_custom_button(__("Approve & Send Link"), () => frm.call("approve").then(() => frm.reload_doc())).addClass("btn-primary");
			frm.add_custom_button(__("Reject"), () => frm.call("reject").then(() => frm.reload_doc()));
		}
		if (frm.doc.status === "Approved") frm.dashboard.add_indicator(__("Downloads {0} / {1} · expires {2}",
			[frm.doc.downloads_used || 0, frm.doc.max_downloads, frappe.datetime.str_to_user(frm.doc.expires_on)]), "green");
	},
});
