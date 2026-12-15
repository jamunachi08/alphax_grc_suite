frappe.pages["grc-audit-calendar"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Annual Audit Calendar"), single_column: true });
	axg.ui.css();
	const st = { year: new Date().getFullYear(), kinds: { audit: 1, obligation: 1, committee: 1 } };
	const $b = $(`<div class="axd"></div>`).appendTo(page.main);
	const yf = page.add_field({ fieldname: "year", label: __("Year"), fieldtype: "Int", default: st.year, change: () => { st.year = yf.get_value() || st.year; load(); } });
	["audit", "obligation", "committee"].forEach((k) => page.add_field({ fieldname: k, label: { audit: __("Audits"), obligation: __("Obligations"), committee: __("Committee meetings") }[k],
		fieldtype: "Check", default: 1, change: function () { st.kinds[k] = this.get_value(); render(); } }));
	page.set_primary_action(__("Roll plan forward"), () => roll(), "refresh");
	page.add_inner_button(__("Refresh"), () => load());
	const COL = { audit: "#1d4f86", obligation: "#1f8a70", committee: "#b8620e" };
	let data = null;

	function load() { frappe.call("alphax_grc_suite.api.dashboards.audit_calendar", { year: st.year }).then((r) => { data = r.message || {}; render(); }); }
	function render() {
		if (!data) return;
		const u = axg.ui, ev = (data.events || []).filter((e) => st.kinds[e.kind]);
		const months = [...Array(12).keys()].map((m) => moment({ year: data.year, month: m, day: 1 }));
		const inMonth = (e, m) => moment(e.start) <= m.clone().endOf("month") && moment(e.end || e.start) >= m;
		$b.html(`
			<div class="axd-kpis">
				${u.kpi(__("Audits"), ev.filter((e) => e.kind === "audit").length)}
				${u.kpi(__("Completed"), ev.filter((e) => e.kind === "audit" && ["Completed", "Closed"].includes(e.status)).length, { tone: "green" })}
				${u.kpi(__("Obligations"), ev.filter((e) => e.kind === "obligation").length)}
				${u.kpi(__("Committee meetings"), ev.filter((e) => e.kind === "committee").length)}
			</div>
			<div class="axd-row" style="grid-template-columns:repeat(auto-fit,minmax(min(100%,270px),1fr))">
			${months.map((m) => {
				const list = ev.filter((e) => inMonth(e, m)).sort((a, b) => (a.start > b.start ? 1 : -1));
				return `<div class="axd-card" style="${m.month() === moment().month() && data.year === moment().year() ? "border-color:var(--primary)" : ""}">
					<h4><span>${u.esc(m.format("MMMM"))}</span><span class="axd-muted">${list.length || ""}</span></h4>
					${list.length ? list.map((e) => `<div data-route='${JSON.stringify(e.route).replace(/'/g, "&#39;")}' style="cursor:pointer;display:flex;gap:8px;align-items:flex-start;padding:5px 0;border-bottom:1px dashed var(--border-color)">
						<span style="width:4px;align-self:stretch;border-radius:2px;background:${COL[e.kind]}"></span>
						<div style="min-width:0"><div style="font-size:12.5px;unicode-bidi:plaintext">${u.esc(e.title)}</div>
						<div class="axd-muted">${u.esc(frappe.datetime.str_to_user(e.start))}${e.end && e.end !== e.start ? " – " + u.esc(frappe.datetime.str_to_user(e.end)) : ""}${e.status ? " · " + u.esc(__(e.status)) : ""}</div></div></div>`).join("")
						: `<div class="axd-muted">${__("Nothing scheduled")}</div>`}
				</div>`;
			}).join("")}</div>`);
		u.bind($b);
	}
	function roll() {
		const d = new frappe.ui.Dialog({ title: __("Roll plan forward"), fields: [
			{ fieldname: "plan", label: __("Audit plan to copy"), fieldtype: "Link", options: "GRC Audit Plan", reqd: 1 },
			{ fieldname: "year", label: __("New plan year"), fieldtype: "Int", default: st.year + 1, reqd: 1 },
			{ fieldtype: "HTML", options: `<p class="axd-muted">${__("Recurring audits (not ad hoc, deferred or cancelled) are copied into a new draft plan with their dates moved to the new year.")}</p>` }],
			primary_action_label: __("Create draft plan"), primary_action(v) {
				frappe.call("alphax_grc_suite.api.dashboards.roll_forward_plan", { audit_plan: v.plan, year: v.year }).then((r) => {
					d.hide(); frappe.set_route("Form", "GRC Audit Plan", r.message);
				});
			} });
		d.show();
	}
	load();
};
