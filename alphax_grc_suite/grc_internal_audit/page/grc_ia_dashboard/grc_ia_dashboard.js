frappe.pages["grc-ia-dashboard"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Internal Audit Dashboard"), single_column: true });
	axg.ui.css();
	const M = "alphax_grc_suite.internal_audit.dashboard.";
	const st = { year: new Date().getFullYear() };
	const ar = (frappe.boot.lang || "").startsWith("ar");
	const $b = $(`<div class="axd axia"></div>`).appendTo(page.main);
	$(`<style>.axia .axia-brief{border-inline-start:4px solid var(--primary,#2490ef)}.axia .axia-brief h3{margin:0 0 6px;font-size:15px}
		.axia .axia-brief ul{margin:6px 0 0;padding-inline-start:18px}.axia .axia-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:12px}@media (max-width:900px){.axia .axia-grid{grid-template-columns:1fr}}.axia .axia-grid>.axd-card{margin:0}
		.axia .axia-aging{display:flex;gap:6px}.axia .axia-aging div{flex:1;text-align:center;border-radius:8px;padding:8px 4px;background:var(--subtle-fg,#f3f3f3)}
		.axia .axia-aging b{display:block;font-size:18px}.axia .axia-aging .t3{background:#fdecea;color:#8a1f11}.axia .axia-aging .t2{background:#fff4e0;color:#7a4b00}</style>`).appendTo(page.main);
	const yf = page.add_field({ fieldname: "year", label: __("Plan year"), fieldtype: "Int", default: st.year, change: () => { st.year = yf.get_value() || st.year; load(); } });
	page.set_primary_action(__("AI Briefing"), () => brief(), "es-line-ai");
	page.add_inner_button(__("Refresh"), () => load());
	page.add_inner_button(__("Audit Calendar"), () => frappe.set_route("grc-audit-calendar"));

	const SEV = { Critical: "#8a1f11", High: "#c0392b", Medium: "#e3b23c", Low: "#2e9d5b", Observation: "#98a2b3" };
	const sevTone = (s) => ({ Critical: "red", High: "red", Medium: "orange", Low: "green" }[s] || "gray");
	const stTone = (s) => ({ Planning: "gray", Fieldwork: "blue", Reporting: "orange", "Follow-up": "green", Closed: "green" }[s] || "gray");

	function load() { frappe.call(M + "get", { year: st.year }).then((r) => render(r.message || {})); }

	function render(d) {
		const u = axg.ui, p = d.plan || {}, un = d.universe || {}, f = d.findings || {}, fu = d.followup || {}, mo = d.monitoring || {}, q = d.quality || {};
		const yr = d.year;
		$b.html(`
			<div class="axia-brief-slot"></div>
			<div class="axd-kpis">
				${u.kpi(__("Plan delivered"), `${p.pct || 0}%`, { tone: (p.pct || 0) >= 60 ? "green" : "", route: ["List", "GRC Audit Engagement"] })}
				${u.kpi(__("Engagements late"), p.late || 0, { tone: p.late ? "red" : "", route: ["List", "GRC Audit Engagement", { status: ["in", ["Planning", "Fieldwork", "Reporting"]] }] })}
				${u.kpi(__("High-risk areas not covered"), un.high_uncovered_count || 0, { tone: un.high_uncovered_count ? "red" : "green", route: ["List", "GRC Auditable Entity", { residual_rating: ["in", ["Critical", "High"]] }] })}
				${u.kpi(__("Open findings"), f.open || 0, { route: ["List", "GRC Finding", { is_draft_observation: 0 }] })}
				${u.kpi(__("Overdue actions"), fu.overdue || 0, { tone: fu.overdue ? "red" : "green", route: ["List", "GRC Action", { reference_doctype: "GRC Finding", is_overdue: 1 }] })}
				${u.kpi(__("Drafts to review"), f.draft_count || 0, { tone: f.draft_count ? "orange" : "", route: ["List", "GRC Finding", { is_draft_observation: 1 }] })}
			</div>
			<div class="axia-grid">
				${u.card(__("Plan {0}: delivery", [yr]), `
					<div class="axd-muted">${__("{0} of {1} engagements in follow-up or closed", [p.done || 0, p.planned || 0])}</div>${u.bar(p.pct || 0)}
					<div class="axia-c-status" style="margin-top:8px"></div>
					<div class="axd-muted">${__("Hours: {0} used of {1} budgeted", [u.num(p.hours_actual), u.num(p.hours_budget)])}</div>`)}
				${u.card(__("Open findings by severity"), `<div class="axia-c-sev"></div>
					<div class="axd-muted">${__("{0} repeat findings · {1} past their due date", [f.repeat || 0, f.overdue || 0])}</div>`)}
				${u.card(__("Findings raised and closed, last 12 months"), `<div class="axia-c-trend"></div>`)}
				${u.card(__("Overdue actions by age (days)"), `<div class="axia-aging">${Object.entries(fu.aging || {}).map(([k, v], i) =>
					`<div class="t${i}"><b>${v}</b><span dir="ltr">${u.esc(k)}</span></div>`).join("")}</div>
					<div class="axd-muted" style="margin-top:8px">${__("Average days to close: {0} · Closed on time: {1} · Waiting for verification: {2}",
						[fu.avg_days_to_close == null ? "-" : fu.avg_days_to_close, fu.on_time_pct == null ? "-" : fu.on_time_pct + "%", fu.pending_verification || 0])}</div>`)}
			</div>
			<div class="axia-grid">
				${u.card(__("Engagements in progress"), u.table([
					{ label: __("Engagement"), html: (r) => `${u.esc(r.title || r.name)}${r.late ? " " + u.pill(__("Late"), "red") : ""}` },
					{ label: __("Status"), html: (r) => u.pill(__(r.status), stTone(r.status)) },
					{ label: __("Procedures"), html: (r) => u.bar(r.progress) },
					{ label: __("Budget used"), num: 1, html: (r) => `${Math.round(r.budget_used_pct || 0)}%${r.over_budget ? " " + u.pill(__("Over"), "red") : ""}` },
				], d.active, (r) => ["Form", "GRC Audit Engagement", r.name], __("No engagements in progress.")))}
				${u.card(__("Draft observations waiting for review"), u.table([
					{ label: __("Observation"), html: (r) => u.esc(r.title || r.name) },
					{ label: __("Severity"), html: (r) => u.pill(__(r.severity), sevTone(r.severity)) },
					{ label: __("Raised from"), html: (r) => `${u.esc(__(r.draft_origin || "Manual"))}<div class="axd-muted">${u.esc(r.source_name || "")}</div>` },
				], f.drafts, (r) => ["Form", "GRC Finding", r.name], __("No drafts waiting.")))}
			</div>
			<div class="axia-grid">
				${u.card(__("Oldest overdue actions"), u.table([
					{ label: __("Action"), html: (r) => u.esc(r.title || r.name) },
					{ label: __("Owner"), html: (r) => u.esc(frappe.user.full_name(r.action_owner) || "") },
					{ label: __("Days overdue"), num: 1, html: (r) => u.pill(String(r.days_overdue), r.days_overdue > 60 ? "red" : "orange") },
				], fu.worst, (r) => ["Form", "GRC Action", r.name], __("No overdue actions.")))}
				${u.card(__("High-risk areas not audited in 12 months"), u.table([
					{ label: __("Auditable entity"), html: (r) => `<span style="unicode-bidi:plaintext">${u.esc(r.entity_name || r.name)}</span>` },
					{ label: __("Residual rating"), html: (r) => u.pill(__(r.residual_rating), sevTone(r.residual_rating)) },
				], un.high_uncovered, (r) => ["Form", "GRC Auditable Entity", r.name], __("Every high-risk area is covered.")))}
				${u.card(__("Recurring themes"), u.table([
					{ label: __("Theme"), field: "theme" }, { label: __("Open findings"), field: "count", num: 1 },
				], f.themes, (r) => ["List", "GRC Finding", { theme: r.theme }], __("No themes recorded yet.")))}
				${u.card(__("Continuous auditing and quality"), `
					<div class="axd-kpis" style="margin:0">
						${u.kpi(__("Open alerts"), mo.alerts || 0, { tone: mo.critical_high ? "red" : "", route: ["List", "GRC Monitoring Alert", { status: ["in", ["New", "Investigating"]] }] })}
						${u.kpi(__("Scheduled analytics"), mo.scheduled_analytics || 0, { route: ["List", "GRC Audit Analytic"] })}
						${u.kpi(__("Average QA score"), q.avg_qa == null ? "-" : q.avg_qa, { route: ["List", "GRC QA Review"] })}
					</div>
					<div class="axd-muted">${__("{0} new alerts · {1} critical or high · {2} analytics with exceptions · {3} areas to re-rate",
						[mo.new || 0, mo.critical_high || 0, mo.with_exceptions || 0, un.rerate || 0])}</div>`)}
			</div>`);
		const sd = p.status || {};
		u.chart($b.find(".axia-c-status")[0], "bar", Object.keys(sd).map((k) => __(k)), [{ name: __("Engagements"), values: Object.values(sd) }],
			{ height: 160, colors: ["#2490ef"] });
		const sv = f.by_severity || {};
		u.chart($b.find(".axia-c-sev")[0], "bar", Object.keys(sv).map((k) => __(k)), [{ name: __("Open findings"), values: Object.values(sv) }],
			{ height: 180, colors: ["#c0392b"] });
		const t = d.trend || {};
		u.chart($b.find(".axia-c-trend")[0], "line", t.labels || [], [{ name: __("Raised"), values: t.raised || [] }, { name: __("Closed"), values: t.closed || [] }],
			{ height: 200, colors: ["#c0392b", "#2e9d5b"], extra: { lineOptions: { regionFill: 0, dotSize: 3 } } });
		u.bind($b);
	}

	function brief() {
		frappe.call({ method: M + "brief", args: { year: st.year, lang: ar ? "ar" : "en" }, freeze: true, freeze_message: __("Writing the briefing...") })
			.then((r) => {
				const m = r.message || {}, x = m.data || {}, u = axg.ui;
				const items = (x.attention || []).map((a) => `<li><b>${u.esc(a.item)}</b>${a.record ? ` (${u.esc(a.record)})` : ""}: ${u.esc(a.why)}</li>`).join("");
				const acts = (x.actions_this_week || []).map((a) => `<li>${u.esc(a)}</li>`).join("");
				$b.find(".axia-brief-slot").html(`<div class="axd-card axia-brief"><h3>${u.esc(x.headline || __("Briefing"))}</h3>
					<div>${frappe.utils.xss_sanitise ? frappe.utils.xss_sanitise(x.summary_html || "") : u.esc(x.summary_html || "")}</div>
					${items ? `<h4>${__("Needs attention")}</h4><ul>${items}</ul>` : ""}
					${acts ? `<h4>${__("Actions this week")}</h4><ul>${acts}</ul>` : ""}
					<div class="axd-muted" style="margin-top:6px">${__("AI draft {0}. Check the figures before sharing.", [u.esc(m.invocation || "")])}</div></div>`);
			});
	}
	load();
};
