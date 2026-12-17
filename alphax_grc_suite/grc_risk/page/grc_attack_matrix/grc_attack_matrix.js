frappe.pages["grc-attack-matrix"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("ATT&CK Coverage Matrix"), single_column: true });
	axg.ui.css();
	const st = { subs: 0 };
	const $b = $(`<div class="axd"></div>`).appendTo(page.main);
	const sub = page.add_field({ fieldname: "subs", label: __("Count sub-techniques"), fieldtype: "Check",
		change: () => { st.subs = sub.get_value() ? 1 : 0; load(); } });
	page.set_primary_action(__("Refresh"), () => load(), "refresh");
	page.add_menu_item(__("ATT&CK Coverage Report"), () => frappe.set_route("query-report", "GRC ATTACK Coverage"));
	page.add_menu_item(__("Load / Update ATT&CK Catalogue"), () =>
		frappe.confirm(__("Load the bundled MITRE ATT&CK catalogue (and update from MITRE if the site can reach it)?"), () =>
			frappe.call({ method: "alphax_grc_suite.api.threat_intel.load_attack", args: { online: 1 }, freeze: true }).then((r) => {
				frappe.msgprint(r.message.summary); load();
			})));
	if (!$("#axk-css").length) $(`<style id="axk-css">
		.axk-grid{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(150px,1fr);gap:6px;overflow-x:auto;padding-bottom:8px}
		.axk-col h5{font-size:12px;font-weight:700;margin:0 0 6px;min-height:34px}.axk-col h5 small{display:block;font-weight:400;color:var(--text-muted)}
		.axk-t{font-size:11px;border-radius:6px;padding:4px 6px;margin-bottom:4px;cursor:pointer;border:1px solid var(--border-color);line-height:1.25}
		.axk-t.c0{background:var(--card-bg)}.axk-t.c1{background:#fdecc8}.axk-t.c2{background:#cfe9d9}.axk-t.c3{background:#8fd0a8}
		.axk-t.th{box-shadow:inset 3px 0 0 #c0392b}.axk-leg span{display:inline-block;margin-inline-end:12px}.axk-leg i{display:inline-block;width:12px;height:12px;border-radius:3px;vertical-align:middle;margin-inline-end:4px;border:1px solid var(--border-color)}
	</style>`).appendTo("head");

	function load() {
		frappe.call("alphax_grc_suite.api.threat_intel.attack_matrix", { include_subtechniques: st.subs }).then((r) => render(r.message || {}));
	}
	function render(d) {
		const u = axg.ui;
		if (!d.tactics || !d.tactics.length) {
			$b.html(`<div class="axd-card axd-empty">${__("The ATT&CK catalogue is not loaded yet. Use the menu: Load / Update ATT&CK Catalogue.")}</div>`);
			return;
		}
		const s = d.summary || {};
		$b.html(`
			<div class="axd-kpis">
				${u.kpi(__("Techniques"), s.techniques || 0)}
				${u.kpi(__("Covered by a control"), (s.covered || 0) + " (" + (s.covered_pct || 0) + "%)", { tone: s.covered_pct >= 50 ? "green" : "orange" })}
				${u.kpi(__("Relevant to your threats"), s.threat_linked || 0, { route: ["List", "GRC Threat"] })}
				${u.kpi(__("Threat techniques uncovered"), s.threat_uncovered || 0, { tone: s.threat_uncovered ? "red" : "green" })}
				${u.kpi(__("Mitigations mapped"), (s.mitigations_mapped || 0) + " / " + (s.mitigations || 0), { route: ["List", "GRC ATTACK Mitigation"] })}
			</div>
			<div class="axd-card"><div class="axk-leg axd-muted small" style="margin-bottom:8px">
				<span><i style="background:var(--card-bg)"></i>${__("No control")}</span><span><i style="background:#fdecc8"></i>${__("Partly mitigated")}</span>
				<span><i style="background:#cfe9d9"></i>${__("Mostly mitigated")}</span><span><i style="background:#8fd0a8"></i>${__("Fully mitigated")}</span>
				<span><i style="box-shadow:inset 3px 0 0 #c0392b"></i>${__("Linked to a threat in your register")}</span></div>
			<div class="axk-grid">${d.tactics.map((t) => `<div class="axk-col"><h5>${u.esc(t.name)}<small>${t.techniques.length} · ${t.covered} ${__("covered")}</small></h5>
				${t.techniques.map((x) => `<div class="axk-t c${x.level}${x.threat ? " th" : ""}" data-id="${u.esc(x.id)}" title="${u.esc(x.id + " · " + (x.controls.join(", ") || __("No control")))}">
					<b>${u.esc(x.id)}</b> ${u.esc(x.name)}</div>`).join("")}</div>`).join("")}</div>
			<div class="axd-muted small" style="margin-top:8px">${u.esc(d.attribution || "")}</div></div>`);
		$b.find(".axk-t").on("click", function () { frappe.set_route("Form", "GRC ATTACK Technique", $(this).data("id")); });
		u.bind($b);
	}
	load();
};
