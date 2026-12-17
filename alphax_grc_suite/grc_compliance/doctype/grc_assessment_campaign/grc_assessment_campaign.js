// Copyright (c) 2026, Neotec Integrated Solutions
frappe.ui.form.on("GRC Assessment Campaign", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.status !== "Closed")
			frm.add_custom_button(frm.doc.status === "Draft" ? __("Launch") : __("Launch New Targets"), () =>
				frappe.confirm(__("Create an assessment for each target without one?"), () =>
					frm.call("launch").then((r) => { frm.reload_doc(); frappe.show_alert(__("{0} assessment(s) created", [r.message])); })));
		frm.add_custom_button(__("Refresh Roll-up"), () => frm.call("rollup").then(() => frm.reload_doc()));
		frm.call("domain_comparison").then((r) => {
			const m = r.message || {};
			const el = frm.fields_dict.rollup_html.$wrapper.empty();
			if (!m.domains || !m.domains.length) return;
			$('<div class="text-muted small mb-2"></div>').text(__("Compliance % by domain")).appendTo(el);
			new frappe.Chart($("<div>").appendTo(el)[0], {
				type: "bar", height: 260, data: { labels: m.domains, datasets: m.series },
				axisOptions: { xIsSeries: 0 }, barOptions: { spaceRatio: 0.4 },
				tooltipOptions: { formatTooltipY: (v) => v + "%" }, animate: 0, disableEntryAnimation: 1,
			});
		});
	},
});
frappe.ui.form.on("GRC Campaign Target", {
	target_type(frm, cdt, cdn) {
		const map = { Company: "Company", "Auditable Entity": "GRC Auditable Entity", Client: "GRC Client Profile" };
		frappe.model.set_value(cdt, cdn, "target_doctype", map[locals[cdt][cdn].target_type]);
		frappe.model.set_value(cdt, cdn, "target", "");
	},
});
