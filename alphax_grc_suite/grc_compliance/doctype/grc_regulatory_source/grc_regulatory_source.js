frappe.ui.form.on("GRC Regulatory Source", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Scan Now"), () => frm.call({ method: "scan_now", doc: frm.doc, freeze: true }).then((r) => {
			const m = r.message || {};
			frappe.msgprint(m.error ? __("Scan failed: {0}", [m.error]) : m.baseline
				? __("First scan: {0} links recorded as the baseline. New publications will open watch items from now on.", [m.links])
				: __("{0} new publication(s) opened as regulatory watch items.", [m.new]));
			frm.reload_doc();
		})).addClass("btn-primary");
		frm.add_custom_button(__("Items Found"), () => frappe.set_route("List", "GRC Regulatory Source Item", { source: frm.doc.name }), __("View"));
	},
});
