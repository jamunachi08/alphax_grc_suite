frappe.pages["grc-ai-automation-centre"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("AI Automation Centre"), single_column: true });
	axg.ui.css();
	const M = "alphax_grc_suite.ai.automation.";
	const ar = (frappe.boot.lang || "").startsWith("ar");
	const st = { days: 30 };
	const $b = $(`<div class="axd axac"></div>`).appendTo(page.main);
	$(`<style>.axac .axac-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:12px}@media (max-width:900px){.axac .axac-grid{grid-template-columns:1fr}}
		.axac .axac-grid>.axd-card{margin:0}.axac .axac-off{opacity:.55}.axac .axac-cat{font-size:11px;color:var(--text-muted);text-transform:uppercase;letter-spacing:.04em;margin:12px 0 4px}
		.axac .axac-row{display:grid;grid-template-columns:minmax(0,2.4fr) 1fr 1.3fr .8fr auto;gap:10px;align-items:center;padding:8px 0;border-top:1px solid var(--border-color)}
		.axac .axac-row .t{font-weight:600}.axac .axac-row .d{font-size:11px;color:var(--text-muted)}@media (max-width:900px){.axac .axac-row{grid-template-columns:1fr 1fr}}</style>`).appendTo(page.main);
	const df = page.add_field({ fieldname: "days", label: __("Period (days)"), fieldtype: "Select", options: "7\n30\n90", default: "30", change: () => { st.days = df.get_value() || 30; load(); } });
	page.set_primary_action(__("New Automation"), () => frappe.new_doc("GRC AI Automation"), "add");
	page.add_inner_button(__("Refresh"), () => load());
	page.add_inner_button(__("All suggestions"), () => frappe.set_route("List", "GRC AI Suggestion"));
	page.add_inner_button(__("Settings"), () => frappe.set_route("Form", "GRC Settings"));

	function load() { frappe.call(M + "centre", { days: st.days }).then((r) => render(r.message || {})); }

	function render(d) {
		const u = axg.ui, by = d.by_status || {};
		const autos = d.automations || [];
		const active = autos.filter((a) => a.enabled && !a.paused).length, paused = autos.filter((a) => a.paused).length;
		const cats = {};
		autos.forEach((a) => (cats[a.category || "Other"] = cats[a.category || "Other"] || []).push(a));
		$b.html(`
			${d.enabled ? "" : `<div class="alert alert-warning">${__("AI automations are switched off or paused in GRC Settings.")}</div>`}
			<div class="axd-kpis">
				${u.kpi(__("Active automations"), `${active}/${autos.length}`, { tone: paused ? "orange" : "green", route: ["List", "GRC AI Automation"] })}
				${u.kpi(__("Suggestions"), d.suggestions || 0, { route: ["List", "GRC AI Suggestion"] })}
				${u.kpi(__("Waiting for review"), by.Pending || 0, { tone: by.Pending ? "orange" : "", route: ["List", "GRC AI Suggestion", { status: "Pending" }] })}
				${u.kpi(__("Acceptance rate"), d.acceptance == null ? "-" : d.acceptance + "%", { tone: d.acceptance == null ? "" : d.acceptance >= 70 ? "green" : d.acceptance >= 40 ? "orange" : "red" })}
				${u.kpi(__("Hours saved"), d.hours_saved || 0, { tone: "green" })}
				${u.kpi(__("AI cost (USD)"), (d.cost || 0).toFixed(2) + (d.budget ? ` / ${d.budget}` : ""))}
			</div>
			<div class="axac-grid">
				${u.card(__("Suggestions per week"), `<div class="axac-c-trend"></div>`)}
				${u.card(__("Waiting for review"), u.table([
					{ label: __("Suggestion"), html: (r) => `${r.urgent ? u.pill(__("Urgent"), "red") + " " : ""}${u.esc(r.title || r.name)}` },
					{ label: __("Confidence"), num: 1, html: (r) => r.confidence == null ? "-" : Math.round(r.confidence) + "%" },
					{ label: "", html: (r) => `<button class="btn btn-xs btn-default axac-rev" data-n="${u.esc(r.name)}">${__("Review")}</button>` },
				], d.pending, null, __("Nothing waiting. Suggestions appear here and on the record itself.")))}
			</div>
			<div class="axd-card" style="margin-top:12px"><h4><span>${__("Automations")}</span></h4>
				${Object.keys(cats).map((c) => `<div class="axac-cat">${u.esc(__(c))}</div>${cats[c].map((a) => {
					const rate = a.acceptance_rate || 0, dec = (a.accepted || 0) + (a.partly_accepted || 0) + (a.rejected || 0);
					return `<div class="axac-row ${a.enabled && !a.paused ? "" : "axac-off"}">
						<div><a class="t" href="/app/grc-ai-automation/${encodeURIComponent(a.name)}">${u.esc((ar && a.title_ar) || a.title)}</a>
							<div class="d">${u.esc(__(a.trigger))}${a.reference_doctype ? " · " + u.esc(__(a.reference_doctype)) : ""} · ${u.esc(__(a.apply_mode))}</div>
							${a.paused ? `<div class="d" style="color:#c0392b">${u.esc(a.paused_reason || __("Paused"))}</div>` : ""}</div>
						<div><b>${a.suggestions || 0}</b> <span class="d">${__("suggestions")}</span><div class="d">${__("{0} filled automatically", [a.auto_applied || 0])}</div></div>
						<div>${dec ? u.bar(rate) + `<div class="d">${__("{0}% accepted of {1} decided", [Math.round(rate), dec])}</div>` : `<span class="d">${__("No decisions yet")}</span>`}</div>
						<div class="d">${a.last_run_on ? frappe.datetime.str_to_user(a.last_run_on) : __("Not run yet")}</div>
						<div style="white-space:nowrap">${a.paused ? `<button class="btn btn-xs btn-warning axac-resume" data-n="${u.esc(a.name)}">${__("Resume")}</button>` :
							`<button class="btn btn-xs btn-default axac-tog" data-n="${u.esc(a.name)}" data-on="${a.enabled ? 0 : 1}">${a.enabled ? __("Switch off") : __("Switch on")}</button>`}</div>
					</div>`;
				}).join("")}`).join("") || `<div class="axd-empty">${__("No automations yet.")}</div>`}
			</div>`);
		const t = d.trend || {};
		u.chart($b.find(".axac-c-trend")[0], "bar", t.labels || [], [
			{ name: __("Accepted"), values: t.accepted || [] }, { name: __("Rejected"), values: t.rejected || [] }, { name: __("Waiting"), values: t.pending || [] }],
			{ height: 220, colors: ["#2e9d5b", "#c0392b", "#e3b23c"], extra: { barOptions: { stacked: 1, spaceRatio: 0.4 } } });
		$b.find(".axac-rev").on("click", function () { axg.ai_auto.review($(this).data("n"), load); });
		$b.find(".axac-tog").on("click", function () { frappe.xcall(M + "set_enabled", { automation: $(this).data("n"), enabled: $(this).data("on") }).then(load); });
		$b.find(".axac-resume").on("click", function () { frappe.xcall(M + "resume", { automation: $(this).data("n") }).then(load); });
		u.bind($b);
	}
	load();
};
