frappe.pages["grc-quality-scan"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Quality Scan"), single_column: true });
	axg.ui.css();
	const st = { area: null, severity: null, rule: null };
	const $b = $(`<div class="axd"></div>`).appendTo(page.main);
	const af = page.add_field({ fieldname: "area", label: __("Area"), fieldtype: "Select", options: [""],
		change: () => { st.area = af.get_value() || null; st.rule = null; load(); } });
	const sf = page.add_field({ fieldname: "severity", label: __("Severity"), fieldtype: "Select",
		options: [{ value: "", label: "" }, { value: "Error", label: __("Error") }, { value: "Warning", label: __("Warning") }, { value: "Info", label: __("Info") }],
		change: () => { st.severity = sf.get_value() || null; st.rule = null; load(); } });
	page.set_primary_action(__("Run Scan"), () => load(), "refresh");
	const TONE = { Error: "red", Warning: "orange", Info: "blue" };
	let areasSet = false;

	function load() {
		$b.html(`<div class="axd-empty">${__("Scanning…")}</div>`);
		frappe.call("alphax_grc_suite.api.quality.scan", { area: st.area, severity: st.severity }).then((r) => {
			const d = r.message || {};
			if (!areasSet && d.areas && af.df) {
				af.df.options = [{ value: "", label: "" }].concat(d.areas.map((a) => ({ value: a, label: __(a) })));
				af.refresh(); areasSet = true;
			}
			render(d);
		});
	}
	function render(d) {
		const u = axg.ui, s = d.by_severity || {};
		const issues = (d.issues || []).filter((i) => !st.rule || i.rule === st.rule);
		const areas = Object.keys(d.by_area || {}).sort();
		const rules = (d.rules || []).filter((x) => x.count).sort((a, b) => ({ Error: 0, Warning: 1, Info: 2 }[a.severity] - { Error: 0, Warning: 1, Info: 2 }[b.severity]) || b.count - a.count);
		const clean = (d.rules || []).filter((x) => !x.count).length;
		$b.html(`
			<div class="axd-kpis">
				${u.kpi(__("Errors"), s.Error || 0, { tone: s.Error ? "red" : "green" })}
				${u.kpi(__("Warnings"), s.Warning || 0, { tone: s.Warning ? "orange" : "green" })}
				${u.kpi(__("Info"), s.Info || 0)}
				${u.kpi(__("Rules passing"), clean + " / " + (d.rules || []).length, { tone: "green" })}
			</div>
			${d.failed_rules && d.failed_rules.length ? `<div class="axd-card axd-muted">${__("Some rules could not run; see the Error Log")}: ${u.esc(d.failed_rules.join(", "))}</div>` : ""}
			<div class="axd-row">
				${u.card(__("Issues by area"), `<div class="axq-area"></div>`)}
				${u.card(__("Rules with issues"), u.table([
					{ label: __("Rule"), html: (x) => `<a class="axq-rule" data-rule="${u.esc(x.code)}">${u.esc(x.message)}</a>` },
					{ label: __("Severity"), html: (x) => u.pill(__(x.severity), TONE[x.severity]) },
					{ label: __("Count"), field: "count", num: 1 },
				], rules, null, __("No issues. Your records are consistent.")))}
			</div>
			${u.card(st.rule ? __("Issues for the selected rule") : __("All issues"),
				u.table([
					{ label: __("Severity"), html: (i) => u.pill(__(i.severity), TONE[i.severity]) },
					{ label: __("Area"), html: (i) => u.esc(__(i.area)) },
					{ label: __("Record"), html: (i) => `<b>${u.esc(i.title)}</b><div class="axd-muted">${u.esc(i.name)}</div>` },
					{ label: __("Issue"), field: "message" },
				], issues.slice(0, 500), (i) => ["Form", i.doctype, i.name], __("Nothing to show")),
				st.rule ? `<a class="axq-clear small">${__("Show all")}</a>` : `<span class="axd-muted">${d.total > 500 ? __("First 500 of {0}", [d.total]) : ""}</span>`)}
		`);
		// stacked bars: drop empty series (frappe-charts mis-renders an all-zero layer)
		const series = [["Error", "#c0392b"], ["Warning", "#e3b23c"], ["Info", "#5b8def"]]
			.map(([k, c]) => ({ name: __(k), values: areas.map((a) => d.by_area[a][k]), color: c }))
			.filter((s) => s.values.some((v) => v));
		u.chart($b.find(".axq-area")[0], "bar", areas.map((a) => __(a)), series.map(({ name, values }) => ({ name, values })),
			{ colors: series.map((s) => s.color), barOptions: { stacked: 1, spaceRatio: 0.4 }, height: 240 });
		$b.find(".axq-rule").on("click", function () { st.rule = $(this).data("rule"); render(d); });
		$b.find(".axq-clear").on("click", () => { st.rule = null; render(d); });
		u.bind($b);
	}
	load();
};
