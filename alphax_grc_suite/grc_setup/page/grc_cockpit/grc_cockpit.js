frappe.pages["grc-cockpit"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("GRC Cockpit"), single_column: true });
	const cockpit = new AlphaXGRCCockpit(page);
	wrapper.cockpit = cockpit;
	cockpit.refresh();
};

frappe.pages["grc-cockpit"].on_page_show = function (wrapper) {
	wrapper.cockpit && wrapper.cockpit.refresh();
};

class AlphaXGRCCockpit {
	constructor(page) {
		this.page = page;
		this.mode = "residual";
		this.company = null;
		this.$body = $(`<div class="axg-cockpit"></div>`).appendTo(page.main);
		page.set_primary_action(__("New Risk"), () => frappe.new_doc("GRC Risk"), "add");
		page.add_inner_button(__("Refresh"), () => this.refresh());
		page.add_menu_item(__("Run all daily checks"), () => this.run_all());
		page.add_menu_item(__("Load demo data"), () =>
			frappe.confirm(__("Create the demo dataset? It is tagged [DEMO] and can be deleted later."), () =>
				frappe.call("alphax_grc_suite.setup.install.load_demo_data").then(() => this.refresh())
			)
		);
		page.add_menu_item(__("Remediation simulator"), () => this.simulator());
		page.add_menu_item(__("Compliance calendar"), () => frappe.set_route("query-report", "GRC Compliance Calendar"));
		page.add_menu_item(__("Decision ledger"), () => frappe.set_route("query-report", "GRC Decision Ledger"));
		page.add_menu_item(__("GRC Settings"), () => frappe.set_route("Form", "GRC Settings"));
		this.company_field = page.add_field({
			fieldname: "company", label: __("Company"), fieldtype: "Link", options: "Company",
			change: () => { this.company = this.company_field.get_value(); this.refresh(); },
		});
	}

	refresh() {
		frappe.call({
			method: "alphax_grc_suite.api.cockpit.cockpit_data",
			args: { company: this.company },
			callback: (r) => { this.data = r.message; this.render(); },
		});
	}

	run_all() {
		frappe.call({
			method: "frappe.client.get_list",
			args: { doctype: "GRC Check", filters: { enabled: 1, frequency: ["in", ["Daily", "Hourly"]] }, pluck: "name", limit_page_length: 100 },
		}).then(async (r) => {
			const names = r.message || [];
			for (let i = 0; i < names.length; i++) {
				frappe.show_progress(__("Running checks"), i, names.length, names[i]);
				await frappe.call("alphax_grc_suite.monitoring.runner.run_now", { check: names[i] });
			}
			frappe.hide_progress();
			this.refresh();
		});
	}

	render() {
		const d = this.data, k = d.kpis;
		const tile = (label, value, route, tone = "") =>
			`<div class="axg-tile ${tone}" data-route='${JSON.stringify(route || null)}'>
				<div class="axg-tile-value">${value ?? 0}</div><div class="axg-tile-label">${label}</div></div>`;
		const ack = d.my_acknowledgements
			? `<div class="axg-banner">${__("You have {0} policy acknowledgement(s) pending.", [d.my_acknowledgements])}
				<a data-route='["List","GRC Policy Acknowledgement",{"status":"Pending"}]'>${__("Review now")}</a></div>`
			: "";
		this.$body.html(`
			${ack}
			<div class="axg-tiles">
				${tile(__("Open risks"), k.open_risks, ["List", "GRC Risk", { status: ["!=", "Closed"] }])}
				${tile(__("High / critical residual"), k.high_risks, ["List", "GRC Risk", { residual_rating: ["in", ["High", "Critical"]] }], k.high_risks ? "is-red" : "")}
				${tile(__("Outside appetite"), k.outside_appetite, ["List", "GRC Risk", { within_appetite: 0 }], k.outside_appetite ? "is-amber" : "")}
				${tile(__("Control effectiveness"), (k.control_effectiveness || 0) + "%", ["List", "GRC Control"])}
				${tile(__("Overdue findings"), k.overdue_findings, ["List", "GRC Finding", { is_overdue: 1 }], k.overdue_findings ? "is-red" : "")}
				${tile(__("Overdue actions"), k.overdue_actions, ["List", "GRC Action", { is_overdue: 1 }], k.overdue_actions ? "is-amber" : "")}
				${tile(__("Failing checks"), k.checks_failing, ["List", "GRC Check", { last_status: ["in", ["Fail", "Error"]] }], k.checks_failing ? "is-red" : "")}
				${tile(__("Evidence expiring"), k.evidence_expiring, ["List", "GRC Evidence", { status: ["in", ["Expiring", "Expired"]] }], k.evidence_expiring ? "is-amber" : "")}
				${tile(__("Open incidents"), k.open_incidents, ["List", "GRC Incident", { status: ["!=", "Closed"] }])}
				${tile(__("DSRs due in 7 days"), k.dsr_due_7d, ["List", "GRC Data Subject Request"], k.dsr_due_7d ? "is-amber" : "")}
				${tile(__("High-risk vendors"), k.vendors_high, ["List", "GRC Third Party", { risk_tier: ["in", ["High", "Critical"]] }])}
				${tile(__("Immediate-priority findings"), k.immediate_findings, ["List", "GRC Finding", { priority_band: "Immediate", status: ["not in", ["Closed", "Risk Accepted"]] }], k.immediate_findings ? "is-red" : "")}
				${tile(__("Exposure index"), k.exposure_index, null)}
				${tile(__("Obligations due in 30 days"), k.obligations_due_30d, ["query-report", "GRC Compliance Calendar"], k.obligations_due_30d ? "is-amber" : "")}
				${tile(__("High-risk AI systems"), k.ai_systems_high, ["List", "GRC AI System", { risk_class: ["in", ["High", "Prohibited"]] }])}
			</div>
			<div class="axg-grid">
				<div class="axg-card"><div class="axg-card-head"><span>${__("Risk heat map")}</span>
					<div class="btn-group btn-group-xs axg-mode">
						<button class="btn btn-default ${this.mode === "inherent" ? "active" : ""}" data-mode="inherent">${__("Inherent")}</button>
						<button class="btn btn-default ${this.mode === "residual" ? "active" : ""}" data-mode="residual">${__("Residual")}</button>
					</div></div>${this.heatmap(d.heatmap[this.mode])}</div>
				<div class="axg-card"><div class="axg-card-head"><span>${__("Framework readiness")}</span></div>${this.readiness(d.readiness)}</div>
			</div>
			<div class="axg-grid">
				<div class="axg-card"><div class="axg-card-head"><span>${__("Top residual risks")}</span></div>${this.risks(d.top_risks)}</div>
				<div class="axg-card"><div class="axg-card-head"><span>${__("Continuous control monitoring")}</span></div>${this.checks(d.checks)}</div>
			</div>
			<div class="axg-grid">
				<div class="axg-card"><div class="axg-card-head"><span>${__("Quantified risk (SAR)")}</span></div>${this.quant(d.quantified)}</div>
				<div class="axg-card"><div class="axg-card-head"><span>${__("Trends (daily snapshots)")}</span></div>${this.trends(d.trend)}</div>
			</div>
			<div class="axg-card"><div class="axg-card-head"><span>${__("Open incidents & notification clocks")}</span></div>${this.incidents(d.incidents)}</div>
		`);
		this.bind();
	}

	simulator() {
		frappe.call("alphax_grc_suite.api.simulator.simulate").then((r) => {
			const rows = r.message || [];
			const html = `<p class="text-muted">${__("Exposure index = sum of open finding priority scores. Readiness gains are per framework.")}</p>
				<table class="table table-sm table-bordered"><thead><tr><th>${__("Scenario")}</th><th class="text-right">${__("Fixes")}</th>
				<th class="text-right">${__("Exposure")}</th><th class="text-right">${__("Reduction")}</th><th>${__("Readiness gains")}</th></tr></thead><tbody>
				${rows.map((s) => `<tr><td>${s.label}</td><td class="text-right">${s.actions}</td>
					<td class="text-right">${s.exposure_before} → ${s.exposure_after}</td><td class="text-right"><b>${s.reduction_pct}%</b></td>
					<td>${s.frameworks.map((f) => `${f.framework}: +${f.gain}`).join("<br>") || "—"}</td></tr>`).join("")}</tbody></table>`;
			const d = new frappe.ui.Dialog({ title: __("Remediation simulator"), size: "large", fields: [{ fieldtype: "HTML", fieldname: "out" }] });
			d.fields_dict.out.$wrapper.html(rows.length ? html : __("No open findings."));
			d.show();
		});
	}

	money(v) { return format_currency(v || 0, "SAR", 0); }

	quant(q) {
		if (!q || !q.count) return `<div class="text-muted">${__("No loss scenarios yet. Quantify your top risks in SAR with GRC Loss Scenario.")}</div>`;
		return `<div class="axg-quant"><div><div class="axg-tile-value">${this.money(q.total_ale)}</div><div class="axg-tile-label">${__("Expected annual loss")}</div></div>
			<div><div class="axg-tile-value is-amber">${this.money(q.total_p90)}</div><div class="axg-tile-label">${__("Bad year (P90, summed)")}</div></div></div>
			<table class="table table-sm axg-table"><tbody>${q.top.map((r) => `<tr data-route='["Form","GRC Loss Scenario","${r.name}"]'>
			<td>${frappe.utils.escape_html(r.scenario_name)}</td><td class="text-right">${this.money(r.ale_mean)}</td>
			<td class="text-right">${r.rosi ? __("ROSI {0}%", [r.rosi]) : ""}</td></tr>`).join("")}</tbody></table>`;
	}

	spark(values, color) {
		const v = values.map((x) => +x || 0);
		if (v.length < 2) return `<span class="text-muted">${__("Builds up daily")}</span>`;
		const max = Math.max(...v), min = Math.min(...v), w = 220, h = 36;
		const pts = v.map((x, i) => `${(i * w / (v.length - 1)).toFixed(1)},${(h - 2 - (max === min ? h / 2 : (x - min) * (h - 4) / (max - min))).toFixed(1)}`).join(" ");
		return `<svg width="${w}" height="${h}" viewBox="0 0 ${w} ${h}"><polyline fill="none" stroke="${color}" stroke-width="2" points="${pts}"/></svg>`;
	}

	trends(t) {
		if (!t || !t.length) return `<div class="text-muted">${__("The first snapshot is taken tonight; trends appear after two days.")}</div>`;
		const last = t[t.length - 1];
		const row = (label, key, color, fmt) => `<div class="axg-trend"><div><div class="axg-tile-label">${label}</div>
			<b>${fmt ? fmt(last[key]) : last[key]}</b></div>${this.spark(t.map((x) => x[key]), color)}</div>`;
		return row(__("Exposure index"), "exposure_index", "var(--axg-critical)") + row(__("High/critical risks"), "high_risks", "var(--axg-high)")
			+ row(__("Average readiness %"), "avg_readiness", "var(--axg-low)") + row(__("Expected annual loss"), "total_ale", "var(--axg-primary)", (v) => this.money(v));
	}

	band(score, b) {
		if (score >= b.critical) return "critical";
		if (score >= b.high) return "high";
		if (score >= b.medium) return "medium";
		return "low";
	}

	heatmap(h) {
		const L = [...h.likelihood].reverse(), I = h.impact;
		let html = `<table class="axg-heat"><tbody>`;
		L.forEach((l) => {
			html += `<tr><th class="axg-heat-y">${__(l.title)}</th>`;
			I.forEach((i) => {
				const score = l.level * i.level;
				const list = h.cells[`${l.level}x${i.level}`] || [];
				const appetite = score <= h.appetite ? "in-appetite" : "";
				html += `<td class="axg-heat-cell band-${this.band(score, h.bands)} ${appetite}"
					data-l="${l.name}" data-i="${i.name}" title="${list.map((x) => frappe.utils.escape_html(x.title)).join("\n")}">
					${list.length ? `<b>${list.length}</b>` : ""}<small>${score}</small></td>`;
			});
			html += `</tr>`;
		});
		html += `<tr><th></th>${I.map((i) => `<th class="axg-heat-x">${__(i.title)}</th>`).join("")}</tr></tbody></table>
			<div class="axg-legend">${__("Likelihood ↑ · Impact →")} · ${__("Dashed cells are within appetite (≤ {0})", [h.appetite])}</div>`;
		return html;
	}

	readiness(rows) {
		if (!rows.length) return `<div class="text-muted">${__("No active frameworks")}</div>`;
		return rows.map((r) => {
			const tone = r.score >= 80 ? "good" : r.score >= 50 ? "warn" : "bad";
			const tip = `${__("Assessment")}: ${r.parts.assessment}% · ${__("Evidence")}: ${r.parts.evidence}% · ${__("Findings")}: ${r.parts.findings}% · ${__("Policies")}: ${r.parts.policies}%`;
			return `<div class="axg-ready" title="${tip}" data-route='["Form","GRC Framework","${r.framework}"]'>
				<div class="axg-ready-label">${frappe.utils.escape_html(r.title || r.framework)}</div>
				<div class="axg-bar"><div class="axg-bar-fill ${tone}" style="width:${Math.max(2, r.score)}%"></div></div>
				<div class="axg-ready-score">${r.score}%</div></div>`;
		}).join("") + `<div class="axg-legend">${__("Hover a bar to see its four components.")}</div>`;
	}

	risks(rows) {
		if (!rows.length) return `<div class="text-muted">${__("No open risks")}</div>`;
		return `<table class="table table-sm axg-table"><thead><tr><th>${__("Risk")}</th><th>${__("Owner")}</th>
			<th class="text-right">${__("Inh.")}</th><th class="text-right">${__("Res.")}</th><th>${__("Treatment")}</th></tr></thead><tbody>
			${rows.map((r) => `<tr data-route='["Form","GRC Risk","${r.name}"]'>
				<td>${frappe.utils.escape_html(r.title)}${r.within_appetite ? "" : ` <span class="indicator-pill orange">${__("Above appetite")}</span>`}</td>
				<td>${frappe.user.full_name(r.risk_owner)}</td><td class="text-right">${r.inherent_score}</td>
				<td class="text-right"><span class="axg-pill band-${(r.residual_rating || "low").toLowerCase()}">${r.residual_score}</span></td>
				<td>${__(r.treatment || "")}</td></tr>`).join("")}</tbody></table>`;
	}

	checks(rows) {
		const color = { Pass: "green", Fail: "red", Error: "red", Skipped: "gray", "Not Run": "gray" };
		return `<table class="table table-sm axg-table"><tbody>${rows.map((c) => `<tr>
			<td data-route='["Form","GRC Check","${c.name}"]'>${frappe.utils.escape_html(c.title)}</td>
			<td><span class="indicator-pill ${color[c.last_status] || "gray"}">${__(c.last_status || "Not Run")}</span></td>
			<td class="text-right">${c.last_violations || 0}</td>
			<td class="text-right"><button class="btn btn-xs btn-default axg-run" data-check="${c.name}">${__("Run")}</button></td>
			</tr>`).join("")}</tbody></table>`;
	}

	incidents(rows) {
		if (!rows.length) return `<div class="text-muted">${__("No open incidents")}</div>`;
		return `<table class="table table-sm axg-table"><tbody>${rows.map((x) => {
			let clock = "";
			if (x.notify_deadline && !x.sdaia_notified_on) {
				const hrs = (moment(x.notify_deadline) - moment()) / 36e5;
				clock = hrs < 0
					? `<span class="indicator-pill red">${__("Notification overdue by {0} h", [Math.abs(hrs).toFixed(1)])}</span>`
					: `<span class="indicator-pill ${hrs < 24 ? "orange" : "blue"}">${__("{0} h to notify SDAIA", [hrs.toFixed(1)])}</span>`;
			} else if (x.sdaia_notified_on) {
				clock = `<span class="indicator-pill green">${__("Regulator notified")}</span>`;
			}
			return `<tr data-route='["Form","GRC Incident","${x.name}"]'><td>${x.name}</td><td>${frappe.utils.escape_html(x.title)}</td>
				<td>${__(x.severity)}</td><td>${__(x.status)}</td><td>${clock}</td></tr>`;
		}).join("")}</tbody></table>`;
	}

	bind() {
		const me = this;
		this.$body.find("[data-route]").on("click", function (e) {
			if ($(e.target).closest(".axg-run").length) return;
			const route = $(this).data("route");
			if (!route) return;
			if (route[0] === "List" && route[2]) frappe.set_route("List", route[1], route[2]);
			else if (route[0] === "query-report") frappe.set_route("query-report", route[1]);
			else frappe.set_route(...route);
		});
		this.$body.find(".axg-mode button").on("click", function () { me.mode = $(this).data("mode"); me.render(); });
		this.$body.find(".axg-heat-cell").on("click", function () {
			const pre = me.mode === "inherent" ? "inherent_" : "residual_";
			frappe.set_route("List", "GRC Risk", { [pre + "likelihood"]: $(this).data("l"), [pre + "impact"]: $(this).data("i") });
		});
		this.$body.find(".axg-run").on("click", function () {
			const btn = $(this).prop("disabled", true);
			frappe.call("alphax_grc_suite.monitoring.runner.run_now", { check: btn.data("check") }).then((r) => {
				frappe.show_alert({ message: `${r.message.status}: ${r.message.message}`, indicator: r.message.status === "Pass" ? "green" : "red" });
				me.refresh();
			});
		});
	}
}
