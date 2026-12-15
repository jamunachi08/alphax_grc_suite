frappe.pages["grc-kpi-dashboard"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("KPI Dashboard"), single_column: true });
	axg.ui.css();
	const st = { client: null, year: new Date().getFullYear() };
	const $b = $(`<div class="axd"></div>`).appendTo(page.main);
	const clf = page.add_field({ fieldname: "client", label: __("Client"), fieldtype: "Link", options: "GRC Client Profile", change: () => { st.client = clf.get_value(); load(); } });
	const yf = page.add_field({ fieldname: "year", label: __("Year"), fieldtype: "Int", default: st.year, change: () => { st.year = yf.get_value() || st.year; load(); } });
	page.set_primary_action(__("New KPI"), () => frappe.new_doc("GRC KPI", { client: st.client }), "add");
	page.add_inner_button(__("Refresh"), () => load());
	const ar = (frappe.boot.lang || "").startsWith("ar");

	function load() { frappe.call("alphax_grc_suite.api.dashboards.kpi_dashboard", { client: st.client, year: st.year }).then((r) => render(r.message || {})); }
	function render(d) {
		const u = axg.ui, s = d.summary || {};
		const name = (k) => (ar && k.indicator_name_ar) || k.indicator_name;
		const kpis = d.kpis || [];
		$b.html(`
			<div class="axd-kpis">
				${u.kpi(__("KPIs"), s.kpis || 0, { route: ["List", "GRC KPI"] })}
				${u.kpi(__("Measured this year"), s.measured || 0)}
				${u.kpi(__("On Track"), s.on_track || 0, { tone: "green" })}
				${u.kpi(__("Off Track"), s.off_track || 0, { tone: s.off_track ? "red" : "" })}
			</div>
			${kpis.length ? `<div class="axd-row">${kpis.map((k, i) => `<div class="axd-card" data-route='${JSON.stringify(["Form", "GRC KPI", k.name])}' style="cursor:pointer">
				<h4><span style="unicode-bidi:plaintext">${u.esc(k.kpi_id ? k.kpi_id + ". " : "")}${u.esc(name(k))}</span>${k.on_track == null ? u.pill(__("No Data"), "gray") : u.pill(k.on_track ? __("On Track") : __("Off Track"), k.on_track ? "green" : "red")}</h4>
				<div class="axd-muted">${u.esc(__(k.cybersecurity_domain || ""))} · ${u.esc(__(k.frequency || ""))}</div><div class="axk-c${i}"></div></div>`).join("")}</div>`
				: `<div class="axd-empty">${__("No KPIs yet.")}</div>`}`);
		kpis.forEach((k, i) => {
			if (!k.actuals.some((v) => v != null) && !k.targets.some((v) => v)) return;
			u.chart($b.find(".axk-c" + i)[0], "bar", ["Q1", "Q2", "Q3", "Q4"].map((q) => __(q)),
				[{ name: __("Target"), values: k.targets.map((v) => v || 0), chartType: "line" }, { name: __("Actual"), values: k.actuals.map((v) => v || 0), chartType: "bar" }],
				{ height: 170, colors: ["#98a2b3", "#1f8a70"], extra: { type: "axis-mixed" } });
		});
		u.bind($b);
	}
	load();
};
