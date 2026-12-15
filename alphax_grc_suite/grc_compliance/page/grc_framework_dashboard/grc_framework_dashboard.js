frappe.pages["grc-framework-dashboard"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Framework Dashboard"), single_column: true });
	axg.ui.css();
	const st = { framework: frappe.route_options && frappe.route_options.framework, client: null };
	frappe.route_options = null;
	const $b = $(`<div class="axd"></div>`).appendTo(page.main);
	const fwf = page.add_field({ fieldname: "framework", label: __("Framework"), fieldtype: "Link", options: "GRC Framework",
		change: () => { st.framework = fwf.get_value(); load(); } });
	const clf = page.add_field({ fieldname: "client", label: __("Client"), fieldtype: "Link", options: "GRC Client Profile",
		change: () => { st.client = clf.get_value(); load(); } });
	page.set_primary_action(__("New Assessment"), () => frappe.new_doc("GRC Assessment", { framework: st.framework, client: st.client }), "add");
	page.add_inner_button(__("Refresh"), () => load());
	page.add_menu_item(__("Framework Coverage"), () => frappe.set_route("query-report", "GRC Framework Coverage", { framework: st.framework }));
	page.add_menu_item(__("Statement of Applicability"), () => frappe.set_route("query-report", "GRC Statement of Applicability"));
	const ar = (frappe.boot.lang || "").startsWith("ar");
	const T = (r) => (ar && r.title_ar) || r.title || r.ref_id || r.name;

	function load() {
		frappe.call("alphax_grc_suite.api.dashboards.framework_dashboard", { framework: st.framework, client: st.client }).then((r) => {
			const d = r.message || {};
			if (!d.frameworks || !d.frameworks.length) { $b.html(`<div class="axd-empty">${__("No active frameworks")}</div>`); return; }
			st.framework = d.framework; if (fwf.get_value() !== d.framework) fwf.set_value(d.framework);
			render(d);
		});
	}
	function render(d) {
		const u = axg.ui, t = d.totals || {}, rd = d.readiness || {}, p = rd.parts || {};
		const sev = d.findings || {}, openF = Object.values(sev).reduce((a, b) => a + b, 0);
		const applicable = (d.requirements || 0) - (t["Not Applicable"] || 0);
		const comp = applicable ? Math.round(((t["Implemented"] || 0) + 0.5 * (t["Partially Implemented"] || 0)) * 1000 / applicable) / 10 : 0;
		$b.html(`
			<div class="axd-card"><h4><span>${u.esc(d.title)}</span><span class="axd-muted">${u.esc(d.issuer || "")}</span></h4>
				<div class="axd-muted">${d.assessment ? __("Latest assessment: {0} ({1})", [u.esc(d.assessment.title || d.assessment.name), __(d.assessment.status)]) : __("No assessment yet. Start one with New Assessment.")}</div></div>
			<div class="axd-kpis">
				${u.kpi(__("Readiness"), (rd.score || 0) + "%", { tone: rd.score >= 80 ? "green" : rd.score >= 50 ? "orange" : "red" })}
				${u.kpi(__("Compliance %"), comp + "%", { route: d.assessment ? ["Form", "GRC Assessment", d.assessment.name] : null })}
				${u.kpi(__("Requirements"), d.requirements || 0, { route: ["List", "GRC Requirement", { framework: d.framework, is_group: 0 }] })}
				${u.kpi(__("Covered by controls"), (d.mapped || 0) + " / " + (d.requirements || 0), { route: ["query-report", "GRC Control Mapping Matrix"] })}
				${u.kpi(__("Gaps"), d.gap_count || 0, { tone: d.gap_count ? "red" : "green" })}
				${u.kpi(__("Open findings"), openF, { tone: openF ? "orange" : "", route: ["List", "GRC Finding", { framework: d.framework, status: ["not in", ["Closed", "Risk Accepted"]] }] })}
			</div>
			<div class="axd-row">
				<div class="axd-card"><h4><span>${__("Status of requirements")}</span></h4><div class="axf-donut"></div></div>
				<div class="axd-card"><h4><span>${__("Readiness score parts")}</span></h4>
					${[["Assessment Compliance", p.assessment], ["Evidence Currency", p.evidence], ["Open Findings", p.findings], ["Policy Health", p.policies]]
						.map(([l, v]) => `<div style="display:grid;grid-template-columns:150px 1fr 50px;gap:10px;align-items:center;margin:8px 0"><span class="axd-muted">${__(l)}</span>${u.bar(v)}<b style="text-align:end">${v || 0}%</b></div>`).join("")}
				</div>
			</div>
			${u.card(__("Compliance by domain"), u.table([
				{ label: __("Domain"), html: (r) => `<b>${u.esc(r.ref_id || "")}</b> ${u.esc(T(r))}` },
				{ label: __("Requirements"), field: "total", num: 1 },
				{ label: __("Implemented"), field: "Implemented", num: 1 },
				{ label: __("Partially"), field: "Partially Implemented", num: 1 },
				{ label: __("Not Implemented"), field: "Not Implemented", num: 1 },
				{ label: __("Not Assessed"), field: "Not Assessed", num: 1 },
				{ label: __("Compliance %"), html: (r) => `<div style="display:flex;gap:8px;align-items:center">${u.bar(r.compliance)}<span>${r.compliance}%</span></div>` },
				{ label: __("Control coverage"), html: (r) => `${r.coverage}%` },
			], d.domains, (r) => ["Form", "GRC Requirement", r.name], __("This framework has no requirements yet.")))}
			${u.card(__("Gaps to close"), u.table([
				{ label: __("Ref"), field: "ref_id" }, { label: __("Requirement"), html: (r) => u.esc(T(r)) },
				{ label: __("Domain"), field: "domain" },
				{ label: __("Status"), html: (r) => u.pill(__(r.status), r.status === "Not Implemented" ? "red" : "orange") },
				{ label: __("Finding"), html: (r) => r.finding ? u.esc(r.finding) : `<span class="axd-muted">—</span>` },
			], d.gaps, (r) => r.finding ? ["Form", "GRC Finding", r.finding] : ["Form", "GRC Requirement", r.requirement], __("No gaps recorded.")),
				d.gap_count > (d.gaps || []).length ? `<span class="axd-muted">${__("Showing {0} of {1}", [d.gaps.length, d.gap_count])}</span>` : "")}
		`);
		const labels = ["Implemented", "Partially Implemented", "Not Implemented", "Not Applicable", "Not Assessed"];
		u.chart($b.find(".axf-donut")[0], "donut", labels.map((l) => __(l)), [{ values: labels.map((l) => t[l] || 0) }],
			{ colors: ["#2e9d5b", "#e3b23c", "#c0392b", "#98a2b3", "#d0d5dd"], height: 240 });
		u.bind($b);
	}
	load();
};
