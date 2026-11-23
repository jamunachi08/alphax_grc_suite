frappe.ui.form.on("GRC Check", {
	refresh(frm) {
		if (!frm.is_new()) {
			frm.add_custom_button(__("Run Now"), () => frm.call("run_now").then((r) => {
				frappe.show_alert({ message: `${r.message.status}: ${r.message.message}`, indicator: r.message.status === "Pass" ? "green" : "red" });
				frm.reload_doc(); })).addClass("btn-primary");
			frm.add_custom_button(__("Run History"), () => frappe.set_route("List", "GRC Check Run", { check: frm.doc.name }));
		}
		frm.set_df_property("method", "description", __("Pick from the built-in catalog"));
	},
	method(frm) {},
	check_type(frm) {
		if (frm.doc.check_type !== "Built-in") return;
		frappe.call("alphax_grc_suite.monitoring.runner.builtin_catalog").then((r) => {
			const opts = (r.message || []).map((x) => x.method);
			frm.set_df_property("method", "description", opts.join(", "));
		});
	},
	onload(frm) { frm.trigger("check_type"); },
});
