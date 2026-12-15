frappe.pages["grc-project-gantt"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Project Gantt"), single_column: true });
	axg.ui.css();
	const st = { plan: frappe.route_options && frappe.route_options.plan };
	frappe.route_options = null;
	const $b = $(`<div class="axd"></div>`).appendTo(page.main);
	const pf = page.add_field({ fieldname: "plan", label: __("Project Plan"), fieldtype: "Link", options: "GRC Project Plan",
		change: () => { st.plan = pf.get_value(); load(); } });
	page.set_primary_action(__("Open plan"), () => st.plan && frappe.set_route("Form", "GRC Project Plan", st.plan), "edit");
	page.add_inner_button(__("Refresh"), () => load());

	function load() {
		frappe.call("alphax_grc_suite.api.dashboards.gantt", { plan: st.plan }).then((r) => {
			const d = r.message || {};
			if (!d.plans || !d.plans.length) { $b.html(`<div class="axd-empty">${__("No project plans yet.")}</div>`); return; }
			st.plan = d.plan; if (pf.get_value() !== d.plan) pf.set_value(d.plan);
			render(d);
		});
	}
	function render(d) {
		const u = axg.ui, rtl = document.documentElement.dir === "rtl";
		const tasks = (d.tasks || []).filter((t) => t.start);
		if (!tasks.length) { $b.html(`<div class="axd-empty">${__("This plan has no scheduled tasks. Set a start date on the plan to schedule them.")}</div>`); return; }
		const t0 = moment.min(tasks.map((t) => moment(t.start))), t1 = moment.max(tasks.map((t) => moment(t.end || t.start)));
		const days = Math.max(7, t1.diff(t0, "days") + 1), W = Math.max(720, Math.min(2400, days * 16)), L = 300, RH = 26, H = tasks.length * RH + 40;
		const x = (dt) => { const v = (moment(dt).diff(t0, "days") / days) * W; return rtl ? W - v : v; };
		const today = moment();
		let grid = "";
		for (let m = t0.clone().startOf("month"); m <= t1; m.add(1, "month")) {
			const gx = x(m.isBefore(t0) ? t0 : m);
			grid += `<line x1="${gx}" y1="0" x2="${gx}" y2="${H}" stroke="var(--border-color)"/><text x="${gx + (rtl ? -4 : 4)}" y="14" font-size="11" fill="var(--text-muted)" text-anchor="start">${u.esc(m.format("MMM YY"))}</text>`;
		}
		const col = (t) => t.status === "Complete" ? "#2e9d5b" : t.status === "Blocked" ? "#c0392b" : moment(t.end || t.start).isBefore(today, "day") && t.pct < 100 ? "#d9790a" : "#1d4f86";
		const bars = tasks.map((t, i) => {
			const y = 26 + i * RH, a = x(t.start), b = x(moment(t.end || t.start).add(1, "day")), xs = Math.min(a, b), w = Math.max(3, Math.abs(b - a));
			if (t.milestone) return `<g data-idx="${i}"><path d="M${a} ${y + 3} l8 8 l-8 8 l-8 -8z" fill="#5b3fb5"/></g>`;
			const pw = w * Math.min(100, t.pct || 0) / 100;
			return `<g data-idx="${i}"><rect x="${xs}" y="${y + 4}" width="${w}" height="16" rx="4" fill="${col(t)}" opacity=".25"/>
				<rect x="${rtl ? xs + w - pw : xs}" y="${y + 4}" width="${pw}" height="16" rx="4" fill="${col(t)}"/></g>`;
		}).join("");
		const tx = x(today);
		const names = tasks.map((t, i) => `<div style="height:${RH}px;display:flex;align-items:center;gap:6px;padding-inline:8px;font-size:12px;border-bottom:1px solid var(--border-color);white-space:nowrap;overflow:hidden;text-overflow:ellipsis;${t.milestone ? "font-weight:600" : ""}">
			<span class="axd-muted" style="min-width:34px">${u.esc(t.wbs || "")}</span><span style="unicode-bidi:plaintext" title="${u.esc(t.title)}">${u.esc(t.title)}</span></div>`).join("");
		$b.html(`
			<div class="axd-kpis">
				${u.kpi(__("Overall % Complete"), Math.round(d.pct || 0) + "%")}
				${u.kpi(__("Tasks"), tasks.length)}
				${u.kpi(__("Overdue tasks"), tasks.filter((t) => moment(t.end || t.start).isBefore(today, "day") && t.status !== "Complete").length, { tone: "orange" })}
				${d.spi ? u.kpi(__("Schedule index (SPI)"), d.spi.toFixed(2), { tone: d.spi >= 1 ? "green" : d.spi >= 0.9 ? "orange" : "red" }) : ""}
				${d.cpi ? u.kpi(__("Cost index (CPI)"), d.cpi.toFixed(2), { tone: d.cpi >= 1 ? "green" : d.cpi >= 0.9 ? "orange" : "red" }) : ""}
			</div>
			<div class="axd-card" style="padding:0;overflow:hidden">
				<div style="display:grid;grid-template-columns:${L}px 1fr">
					<div style="border-inline-end:1px solid var(--border-color)"><div style="height:26px;border-bottom:1px solid var(--border-color);padding-inline:8px;font-size:12px;color:var(--text-muted);display:flex;align-items:center">${__("Task")}</div>${names}</div>
					<div style="overflow-x:auto"><svg width="${W}" height="${H}" style="display:block">${grid}
						${tx >= 0 && tx <= W ? `<line x1="${tx}" y1="0" x2="${tx}" y2="${H}" stroke="#c0392b" stroke-dasharray="4 3"/>` : ""}${bars}</svg></div>
				</div>
			</div>
			<div class="axd-muted">${__("Bars show each task's dates; the solid part is % complete. Orange = past its end date, red line = today. Click a task to edit it in the plan.")}</div>`);
		$b.find("svg g[data-idx]").css("cursor", "pointer").on("click", () => frappe.set_route("Form", "GRC Project Plan", d.plan));
	}
	load();
};
