// Copyright (c) 2026, Neotec Integrated Solutions
// Sector demo data: pick packs to load or remove.
frappe.provide("axg");
axg.demo_dialog = function (mode, after) {
	frappe.call("alphax_grc_suite.setup.sector_demo.packs").then((r) => {
		const packs = (r.message || []).filter((p) => (mode === "load" ? !p.loaded : p.loaded));
		if (!packs.length) {
			frappe.msgprint(mode === "load" ? __("All sector demo packs are already loaded.") : __("No sector demo pack is loaded."));
			return;
		}
		const d = new frappe.ui.Dialog({
			title: mode === "load" ? __("Load Sector Demo Data") : __("Remove Sector Demo Data"),
			fields: [
				{ fieldtype: "HTML", fieldname: "intro", options: `<p class="text-muted small">${mode === "load"
					? __("Each sector is a fictional organisation set up as a client, with assets, risks, an assessment, journey, third parties, contracts, vulnerabilities, incidents, findings, privacy records, policies and more. Everything can be removed later.")
					: __("Removes exactly the records each pack created and puts back any shared controls or threats it changed.")}</p>` },
			].concat(packs.map((p) => ({ fieldtype: "Check", fieldname: p.key, default: mode === "load" ? 1 : 0,
				label: `${p.label} · ${p.organisation}${p.loaded ? " (" + __("{0} records", [p.records]) + ")" : ""}` }))),
			primary_action_label: mode === "load" ? __("Load") : __("Remove"),
			primary_action(v) {
				const keys = packs.map((p) => p.key).filter((k) => v[k]);
				if (!keys.length) return;
				d.hide();
				frappe.call({ method: `alphax_grc_suite.setup.sector_demo.${mode === "load" ? "load" : "remove"}`, args: { packs: keys },
					freeze: true, freeze_message: mode === "load" ? __("Creating demo data…") : __("Removing demo data…") })
					.then((x) => {
						const n = (x.message || []).reduce((a, m) => a + (m.records || 0), 0);
						frappe.show_alert({ indicator: "green", message: mode === "load"
							? __("{0} sector pack(s) loaded, {1} records", [keys.length, n]) : __("{0} sector pack(s) removed", [keys.length]) });
						after && after();
					});
			},
		});
		d.show();
	});
};
