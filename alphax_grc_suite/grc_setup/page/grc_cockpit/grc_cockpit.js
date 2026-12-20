frappe.pages["grc-cockpit"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("GRC Cockpit"), single_column: true });
	const cockpit = new AlphaXGRCCockpit(page);
	wrapper.cockpit = cockpit;
	cockpit.refresh();
};

frappe.pages["grc-cockpit"].on_page_show = function (wrapper) {
	wrapper.cockpit && wrapper.cockpit.refresh();
};

const AXO_CSS = `
/* Cockpit overview band (matches the product website) */
.axo { display: grid; grid-template-columns: 170px 1fr; background: #0f2236; border-radius: 14px; overflow: hidden; margin-bottom: 18px; color: #dbe6f1; font-size: 13px; }
.axo-nav { background: #0b1b2c; padding: 14px 10px; display: flex; flex-direction: column; gap: 2px; }
.axo-nav a { color: #b7c7d8; padding: 7px 10px; border-radius: 7px; cursor: pointer; text-decoration: none; }
.axo-nav a:hover { background: #16314a; color: #fff; }
.axo-nav a.active { background: #17504f; color: #fff; }
.axo-main { padding: 16px; display: flex; flex-direction: column; gap: 14px; min-width: 0; }
.axo-kpis { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.axo-kpi, .axo-card { background: #16314a; border-radius: 10px; padding: 14px 16px; }
.axo-kpi { cursor: pointer; } .axo-kpi:hover { background: #1b3a57; }
.axo-kpi-l { color: #a9bccf; font-size: 12px; }
.axo-kpi-v { color: #fff; font-size: 28px; font-weight: 700; margin-top: 4px; }
.axo-kpi-v.bad { color: #f26b4f; } .axo-kpi-v.good { color: #7fe0c0; }
.axo-row { display: grid; grid-template-columns: 1fr 1.2fr; gap: 12px; }
.axo-h { color: #fff; font-weight: 600; font-size: 14px; margin-bottom: 10px; display: flex; justify-content: space-between; }
.axo-sub, .axo-legend, .axo-empty { color: #a9bccf; font-size: 12px; }
.axo-legend { margin-top: 8px; } .axo-empty { padding: 20px 0; }
.axo a { color: #7fe0c0; cursor: pointer; }
.axo-heat { display: grid; gap: 5px; }
.axo-cell { height: 34px; border-radius: 5px; cursor: pointer; display: flex; align-items: center; justify-content: center; }
.axo-cell span { background: #fff; color: #0f2236; border-radius: 50%; width: 22px; height: 22px; font-size: 11px; font-weight: 700; display: flex; align-items: center; justify-content: center; }
.axo-chart { width: 100%; height: 170px; display: block; }
.axo-legend .dot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; margin: 0 4px 0 8px; }
.axo-legend .dot.g { background: #7fe0c0; margin-inline-start: 0; } .axo-legend .dot.r { background: #f26b4f; }
.axo-draft { color: #dbe6f1; margin-bottom: 12px; unicode-bidi: plaintext; }
.axo-actions { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.axo-btn { background: transparent; color: #dbe6f1; border: 1px solid #7f95ab; border-radius: 6px; padding: 5px 18px; }
.axo-btn.ok { background: #1f8f6a; border-color: #1f8f6a; color: #fff; }
.axo-btn:disabled { opacity: .5; }
.axo-note { color: #a9bccf; font-size: 12px; }
.axo-more { font-size: 12px; font-weight: 400; }
.axg-section-title { font-weight: 600; color: var(--text-muted); margin: 4px 0 10px; }
@media (max-width: 900px) { .axo { grid-template-columns: 1fr; } .axo-nav { flex-direction: row; flex-wrap: wrap; } .axo-kpis { grid-template-columns: repeat(2, 1fr); } .axo-row { grid-template-columns: 1fr; } }
.axg-heat { table-layout: fixed; } .axg-heat th.axg-heat-y { width: 110px; }
.axo-ver { color: #6f87a0; font-size: 11px; margin-top: auto; padding: 10px 10px 0; }
`;

class AlphaXGRCCockpit {
	constructor(page) {
		this.page = page;
		this.mode = "residual";
		this.company = null;
		if (!document.getElementById("axo-style")) $(`<style id="axo-style">${AXO_CSS}</style>`).appendTo("head");
		this.$body = $(`<div class="axg-cockpit"></div>`).appendTo(page.main);
		page.set_primary_action(__("New Risk"), () => frappe.new_doc("GRC Risk"), "add");
		page.add_inner_button(__("Refresh"), () => this.refresh());
		page.add_menu_item(__("Run all daily checks"), () => this.run_all());
		page.add_menu_item(__("Load sector demo data"), () => axg.demo_dialog("load", () => this.refresh()));
		page.add_menu_item(__("Remove sector demo data"), () => axg.demo_dialog("remove", () => this.refresh()));
		page.add_menu_item(__("Load sample company (logistics)"), () =>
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
			${this.overview(d)}
			<div class="axg-section-title">${__("Details")}</div>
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

	overview(d) {
		const o = d.overview || {}, k = d.kpis;
		const fw = d.readiness || [];
		const ready = fw.length ? Math.round(fw.reduce((a, r) => a + (+r.score || 0), 0) / fw.length) : 0;
		const nav = [
			[__("Cockpit"), null], [__("Audit universe"), ["List", "GRC Auditable Entity"]],
			[__("Engagements"), ["List", "GRC Audit Engagement"]], [__("Risks"), ["List", "GRC Risk"]],
			[__("Controls"), ["List", "GRC Control"]], [__("Compliance"), ["List", "GRC Assessment"]],
			[__("Incidents"), ["List", "GRC Incident"]], [__("Continuity"), ["List", "GRC Continuity Plan"]],
			[__("Reg. changes"), ["List", "GRC Regulatory Change"]], [__("AI activity"), ["List", "GRC AI Invocation"]],
			[__("Quality Scan"), ["grc-quality-scan"]], [__("ATT&CK Coverage"), ["grc-attack-matrix"]],
			[__("Journeys"), ["List", "GRC Journey"]], [__("Process Map"), ["grc-process-map"]],
		];
		const a = o.assurance || {};
		const ver = `<div class="axo-ver">AlphaX GRC ${frappe.utils.escape_html(d.version || "")}</div>`;
		const kpi = (label, value, route, tone) => `<div class="axo-kpi" data-route='${JSON.stringify(route)}'>
			<div class="axo-kpi-l">${label}</div><div class="axo-kpi-v ${tone || ""}">${value}</div></div>`;
		return `<div class="axo">
			<div class="axo-nav">${nav.map(([l, r], i) => `<a class="${i ? "" : "active"}" ${r ? `data-route='${JSON.stringify(r)}'` : ""}>${l}</a>`).join("")}${ver}</div>
			<div class="axo-main">
				<div class="axo-kpis">
					${kpi(__("Framework readiness"), ready + "%", ["List", "GRC Framework"], "")}
					${kpi(__("Open audit findings"), o.open_audit_findings || 0, ["List", "GRC Finding", { engagement: ["is", "set"], status: ["not in", ["Closed", "Risk Accepted"]] }], "")}
					${kpi(__("Overdue actions"), k.overdue_actions || 0, ["List", "GRC Action", { is_overdue: 1 }], k.overdue_actions ? "bad" : "")}
					${kpi(__("Controls tested"), o.controls_tested || 0, ["List", "GRC Control Test", { docstatus: 1 }], "good")}
				</div>
				<div class="axo-kpis">
					${kpi(__("Quality scan errors"), a.quality_errors == null ? "–" : a.quality_errors, ["grc-quality-scan"], a.quality_errors ? "bad" : "good")}
					${kpi(__("P1 vulnerabilities"), a.p1_vulns || 0, ["List", "GRC Vulnerability", { priority: ["like", "P1%"], status: ["in", ["Open", "In Remediation"]] }], a.p1_vulns ? "bad" : "good")}
					${kpi(__("ATT&CK coverage"), a.attack_coverage == null ? "–" : a.attack_coverage + "%", ["grc-attack-matrix"], "")}
					${kpi(__("Requirements waiting for me"), a.my_requirements || 0, ["grc-my-requirements"], "")}
				</div>
				<div class="axo-kpis">
					${kpi(__("Open regulatory requirements"), a.rcm_open || 0, ["List", "GRC Compliance Requirement", { stage: ["not in", ["Closed", "Closed - Not Applicable"]] }], "")}
					${kpi(__("Overdue regulatory requirements"), a.rcm_overdue || 0, ["List", "GRC Compliance Requirement", { is_overdue: 1 }], a.rcm_overdue ? "bad" : "good")}
					${kpi(__("Sign-offs waiting for me"), a.rcm_my_signoffs || 0, ["List", "GRC Compliance Requirement", { stage: ["in", ["Validation", "Approval"]] }], a.rcm_my_signoffs ? "bad" : "")}
					${kpi(__("Regulator submissions due in 30 days"), a.rcm_submissions || 0, ["List", "GRC Regulatory Submission", { status: "Planned" }], "")}
				</div>
				<div class="axo-kpis">
					${kpi(__("Connector checks failing"), a.con_failing || 0, ["List", "GRC Connector", {}], a.con_failing ? "bad" : "good")}
					${kpi(__("Agent steps waiting for approval"), a.agent_pending || 0, ["List", "GRC Agent Run", { status: "Approvals Pending" }], a.agent_pending ? "bad" : "")}
					${kpi(__("Board resolutions open for voting"), a.res_open || 0, ["List", "GRC Board Resolution", { status: "Open for Voting" }], "")}
					${kpi(__("New regulator publications (30 days)"), a.reg_new || 0, ["List", "GRC Regulatory Change", { status: "New" }], "")}
				</div>
				<div class="axo-row">
					<div class="axo-card"><div class="axo-h">${__("Residual risk heat map")}</div>${this.mini_heat(d.heatmap.residual)}</div>
					<div class="axo-card"><div class="axo-h">${__("Continuous monitoring")}</div>
						<div class="axo-sub">${__("Records tested vs exceptions, last 12 weeks")}</div>${this.mon_chart(o.monitoring || [])}</div>
				</div>
				${this.ai_card(o.ai_draft || {})}
			</div></div>`;
	}

	mini_heat(h) {
		if (!h || !h.likelihood.length || !h.impact.length)
			return `<div class="axo-empty">${__("Set up likelihood and impact levels in GRC Settings.")}</div>`;
		const L = [...h.likelihood].reverse();
		return `<div class="axo-heat" style="grid-template-columns:repeat(${h.impact.length},1fr)">${L.map((l) => h.impact.map((i) => {
			const list = h.cells[`${l.level}x${i.level}`] || [];
			return `<div class="axo-cell band-${this.band(l.level * i.level, h.bands)}" data-l="${l.name}" data-i="${i.name}"
				title="${frappe.utils.escape_html(__(l.title) + " × " + __(i.title))}${list.length ? "\n" + list.map((x) => frappe.utils.escape_html(x.title)).join("\n") : ""}">
				${list.length ? `<span>${list.length}</span>` : ""}</div>`;
		}).join("")).join("")}</div>
		<div class="axo-legend">${__("Likelihood ↑ · Impact →")} · ${__("Click a cell to open its risks")}</div>`;
	}

	mon_chart(rows) {
		const has = rows.some((r) => r.tested || r.exceptions);
		if (!has) return `<div class="axo-empty">${__("No control tests or analytics runs in the last 12 weeks.")}
			<a data-route='["List","GRC Audit Analytic"]'>${__("Run an analytic")}</a></div>`;
		const w = 520, h = 170, p = 8, n = rows.length;
		const max = Math.max(1, ...rows.map((r) => Math.max(r.tested, r.exceptions)));
		const pts = (key) => rows.map((r, i) => `${(p + i * (w - 2 * p) / (n - 1)).toFixed(1)},${(h - p - r[key] * (h - 2 * p) / max).toFixed(1)}`).join(" ");
		const tested = rows.reduce((a, r) => a + r.tested, 0), exc = rows.reduce((a, r) => a + r.exceptions, 0);
		return `<svg class="axo-chart" viewBox="0 0 ${w} ${h}" preserveAspectRatio="none">
			<polyline points="${pts("tested")}" fill="none" stroke="#7fe0c0" stroke-width="3" vector-effect="non-scaling-stroke"/>
			<polyline points="${pts("exceptions")}" fill="none" stroke="#f26b4f" stroke-width="2.5" stroke-dasharray="7 6" vector-effect="non-scaling-stroke"/></svg>
			<div class="axo-legend"><span class="dot g"></span>${__("Tested")} ${format_number(tested, null, 0)}
			<span class="dot r"></span>${__("Exceptions")} ${format_number(exc, null, 0)}
			${tested ? ` · ${(exc * 100 / tested).toFixed(1)}%` : ""}</div>`;
	}

	ai_card(a) {
		if (!a.pending) return `<div class="axo-card axo-ai"><div class="axo-h">${__("AI drafts awaiting your review")}</div>
			<div class="axo-sub">${__("Nothing waiting. AI drafts you request from findings, engagements and risks appear here for your decision.")}</div></div>`;
		const ref = a.reference_doctype ? `<a data-route='${JSON.stringify(["Form", a.reference_doctype, a.reference_name])}'>${frappe.utils.escape_html(a.reference_name)}</a>` : "";
		return `<div class="axo-card axo-ai"><div class="axo-h">${__("AI draft awaiting your review")}
			${a.pending > 1 ? `<a class="axo-more" data-route='["List","GRC AI Invocation",{"review_status":"Draft","status":"Success"}]'>${__("{0} waiting", [a.pending])}</a>` : ""}</div>
			<div class="axo-draft">${frappe.utils.escape_html(a.skill || "")}${ref ? " · " + ref : ""}: ${frappe.utils.escape_html(a.text || "")}</div>
			<div class="axo-actions"><button class="axo-btn ok" data-review="Accepted" data-inv="${a.name}">${__("Accept")}</button>
			<button class="axo-btn" data-review="Rejected" data-inv="${a.name}">${__("Reject")}</button>
			<a data-route='${JSON.stringify(["Form", "GRC AI Invocation", a.name])}'>${__("Open full draft")}</a>
			<span class="axo-note">${__("Your decision is logged in AI activity")}</span></div></div>`;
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
		this.$body.find(".axo-cell").on("click", function () {
			frappe.set_route("List", "GRC Risk", { residual_likelihood: $(this).data("l"), residual_impact: $(this).data("i") });
		});
		this.$body.find("[data-review]").on("click", function () {
			const b = $(this);
			b.closest(".axo-actions").find("button").prop("disabled", true);
			frappe.call("alphax_grc_suite.internal_audit.ai_api.review", { invocation: b.data("inv"), status: b.data("review") })
				.then(() => { frappe.show_alert({ message: __("Recorded: {0}", [__(b.data("review"))]), indicator: "green" }); me.refresh(); });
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
