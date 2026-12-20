// AlphaX GRC: evidence connector
frappe.ui.form.on("GRC Connector", {
	refresh(frm) {
		frm.trigger("render_help");
		if (!frm.is_new() && frm.doc.enabled)
			frm.add_custom_button(__("Run Now"), () =>
				frm.call({ method: "run_now", doc: frm.doc, freeze: true, freeze_message: __("Running checks...") }).then((r) => {
					const m = r.message || {};
					frappe.msgprint({ title: __("Connector run {0}", [m.run]), indicator: m.failed || m.errors ? "orange" : "green",
						message: `<p>${__("{0} passed, {1} failed, {2} errors", [m.passed, m.failed, m.errors])}</p><pre style="white-space:pre-wrap">${frappe.utils.escape_html((m.log || []).join("\n"))}</pre>` });
					frm.reload_doc();
				})).addClass("btn-primary");
		if (!frm.is_new()) {
			frm.add_custom_button(__("Runs"), () => frappe.set_route("List", "GRC Connector Run", { connector: frm.doc.name }), __("View"));
			frm.add_custom_button(__("Check Results"), () => frappe.set_route("List", "GRC Check", { external_source: `connector-${frm.doc.name}`.slice(0, 60) }), __("View"));
		}
	},
	connector_type(frm) { frm.trigger("render_help"); },
	render_help(frm) {
		const w = frm.get_field("help_html").$wrapper;
		if (!frm.doc.connector_type) return w.html("");
		frappe.call("alphax_grc_suite.grc_automation.doctype.grc_connector.grc_connector.setup_help", { connector_type: frm.doc.connector_type }).then((r) => {
			const h = r.message || {};
			const needs = (h.needs || []).map((n) => `<code>${frappe.utils.escape_html(n)}</code>`).join(" ");
			w.html(`<div class="small" style="background:var(--subtle-fg);padding:10px 12px;border-radius:8px;margin-bottom:8px">
				<div>${frappe.utils.escape_html(h.help || "")}</div>
				${needs ? `<div class="text-muted" style="margin-top:6px">${__("Needs")}: ${needs}</div>` : ""}
				<div class="text-muted" style="margin-top:6px">${__("{0} checks; secrets are stored encrypted and only read when the connector runs.", [(h.tests || []).length])}</div></div>`);
		});
	},
});
