// AlphaX GRC: small UI helpers shared by the dashboard pages (cards, figures, tables, charts, routing). RTL-safe.
window.axg = window.axg || {};
axg.ui = {
	css_done: false,
	css() {
		if (this.css_done || document.getElementById("axg-ui-style")) return;
		this.css_done = true;
		$(`<style id="axg-ui-style">
		.axd{display:flex;flex-direction:column;gap:16px;padding-bottom:30px}
		.axd-row{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,320px),1fr));gap:16px}
		.axd-kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:12px}
		.axd-kpi{background:var(--card-bg);border:1px solid var(--border-color);border-radius:10px;padding:12px 14px;cursor:default}
		.axd-kpi[data-route]{cursor:pointer}.axd-kpi[data-route]:hover{box-shadow:var(--shadow-md)}
		.axd-kpi .v{font-size:24px;font-weight:700;color:var(--text-color)}.axd-kpi .l{font-size:12px;color:var(--text-muted)}
		.axd-kpi.red .v{color:var(--red-600,#c0392b)}.axd-kpi.orange .v{color:var(--orange-600,#d9790a)}.axd-kpi.green .v{color:var(--green-600,#2e9d5b)}
		.axd-card{background:var(--card-bg);border:1px solid var(--border-color);border-radius:10px;padding:14px 16px;min-width:0}
		.axd-card h4{font-size:14px;font-weight:600;margin:0 0 10px;display:flex;justify-content:space-between;gap:8px;align-items:center}
		.axd-muted{color:var(--text-muted);font-size:12px}
		.axd-table{width:100%;font-size:12.5px;border-collapse:collapse}
		.axd-table th{color:var(--text-muted);font-weight:500;text-align:start;padding:6px 8px;border-bottom:1px solid var(--border-color);white-space:nowrap}
		.axd-table td{padding:6px 8px;border-bottom:1px solid var(--border-color);vertical-align:top;unicode-bidi:plaintext;text-align:start}
		.axd-table tr[data-route]{cursor:pointer}.axd-table tr[data-route]:hover td{background:var(--subtle-fg)}
		.axd-table td.n,.axd-table th.n{text-align:end;unicode-bidi:normal}
		.axd-bar{height:8px;background:var(--subtle-fg,#eef1f4);border-radius:5px;overflow:hidden;min-width:60px}
		.axd-bar>span{display:block;height:100%;border-radius:5px}
		.axd-scroll{overflow-x:auto}
		.axd-empty{color:var(--text-muted);padding:18px 0;text-align:center}
		.axd-pill{display:inline-block;border-radius:999px;padding:1px 8px;font-size:11px;font-weight:600;white-space:nowrap}
		.axd-pill.green{background:#e3f6ec;color:#1d6b44}.axd-pill.orange{background:#fdf0dc;color:#8a5208}.axd-pill.red{background:#fde4e1;color:#9b2a1d}
		.axd-pill.gray{background:var(--subtle-fg,#eef1f4);color:var(--text-muted)}.axd-pill.blue{background:#e3eefb;color:#1d4f86}
				[dir=rtl] .axd .frappe-chart, [dir=rtl] .axd .chart-container{direction:ltr}
		</style>`).appendTo("head");
	},
	esc: (s) => frappe.utils.escape_html(s == null ? "" : String(s)),
	num: (v, d = 0) => format_number(v || 0, null, d),
	kpi(label, value, opts = {}) {
		return `<div class="axd-kpi ${opts.tone || ""}" ${opts.route ? `data-route='${JSON.stringify(opts.route)}'` : ""}>
			<div class="v">${value}</div><div class="l">${this.esc(label)}</div></div>`;
	},
	card(title, body, extra = "") {
		return `<div class="axd-card"><h4><span>${this.esc(title)}</span>${extra}</h4>${body}</div>`;
	},
	pill(text, tone) { return `<span class="axd-pill ${tone || "gray"}">${this.esc(text)}</span>`; },
	bar(pct, color) {
		const p = Math.max(0, Math.min(100, +pct || 0));
		const c = color || (p >= 80 ? "#2e9d5b" : p >= 50 ? "#e3b23c" : "#c0392b");
		return `<div class="axd-bar" title="${p}%"><span style="width:${p}%;background:${c}"></span></div>`;
	},
	// cols: [{label, field, num, html(row)}]; route(row) -> route array
	table(cols, rows, route, empty) {
		if (!rows || !rows.length) return `<div class="axd-empty">${this.esc(empty || __("Nothing to show"))}</div>`;
		return `<div class="axd-scroll"><table class="axd-table"><thead><tr>${cols.map((c) => `<th class="${c.num ? "n" : ""}">${c.raw_label || this.esc(c.label)}</th>`).join("")}</tr></thead>
			<tbody>${rows.map((r) => {
				const rt = route ? route(r) : null;
				return `<tr ${rt ? `data-route='${JSON.stringify(rt).replace(/'/g, "&#39;")}'` : ""}>${cols.map((c) => `<td class="${c.num ? "n" : ""}">${c.html ? c.html(r) : this.esc(r[c.field])}</td>`).join("")}</tr>`;
			}).join("")}</tbody></table></div>`;
	},
	chart(el, type, labels, datasets, opts = {}) {
		if (!el) return;
		const total = (datasets || []).reduce((a, d) => a + (d.values || []).reduce((x, y) => x + (+y || 0), 0), 0);
		if (!labels || !labels.length || !total) { el.innerHTML = `<div class="axd-empty">${this.esc(__("Nothing to show"))}</div>`; return; }
		try {
			return new frappe.Chart(el, Object.assign({ type, height: opts.height || 220, data: { labels, datasets }, colors: opts.colors,
				axisOptions: { xIsSeries: 0, shortenYAxisNumbers: 1 }, barOptions: opts.barOptions || { spaceRatio: 0.4 }, truncateLegends: 1,
				// no redraw animation: on resize the window and ResizeObserver both fire, and an animated redraw races the second one
				animate: 0, disableEntryAnimation: 1 }, opts.extra || {}));
		} catch (e) { console.warn("chart", e); }
	},
	bind($root) {
		$root.find("[data-route]").off("click.axd").on("click.axd", function (e) {
			if ($(e.target).closest("button,a[href],input,select").length) return;
			const r = $(this).data("route");
			if (!r) return;
			if (r[0] === "List" && r[2]) frappe.set_route("List", r[1], r[2]);
			else frappe.set_route(...r);
		});
	},
};
