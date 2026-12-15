frappe.pages["grc-report-studio"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Report Studio"), single_column: true });
	axg.ui.css();
	const st = { current: null, defs: [] };
	const $b = $(`<div class="axd"><div class="axd-row" style="grid-template-columns:minmax(220px,280px) minmax(0,1fr)"><div class="axs-list"></div><div class="axs-out"></div></div></div>`).appendTo(page.main);
	page.set_primary_action(__("New report"), () => builder(), "add");
	page.add_inner_button(__("Refresh"), () => list());
	page.add_menu_item(__("All report definitions"), () => frappe.set_route("List", "GRC Report Definition"));
	const u = axg.ui;

	function list() {
		frappe.call("alphax_grc_suite.api.studio.list_definitions").then((r) => {
			st.defs = r.message || [];
			const cats = {};
			st.defs.forEach((d) => (cats[d.category || "General"] = cats[d.category || "General"] || []).push(d));
			$b.find(".axs-list").html(`<div class="axd-card">${Object.keys(cats).sort().map((c) => `<div class="axd-muted" style="margin:10px 0 4px">${u.esc(__(c))}</div>` +
				cats[c].map((d) => `<div class="axs-item" data-name="${u.esc(d.name)}" style="padding:6px 8px;border-radius:6px;cursor:pointer;font-size:13px;${d.name === st.current ? "background:var(--subtle-fg);font-weight:600" : ""}">${u.esc(__(d.report_title))}</div>`).join("")).join("")
				|| `<div class="axd-empty">${__("No reports yet.")}</div>`}</div>`);
			$b.find(".axs-item").on("click", function () { run($(this).data("name")); });
			if (!st.current && st.defs.length) run(st.defs[0].name);
		});
	}
	function run(name) {
		st.current = name;
		$b.find(".axs-item").css({ background: "", fontWeight: "" }).filter(`[data-name="${CSS.escape(name)}"]`).css({ background: "var(--subtle-fg)", fontWeight: 600 });
		$b.find(".axs-out").html(`<div class="axd-card"><div class="axd-empty">${__("Loading…")}</div></div>`);
		frappe.call({ method: "alphax_grc_suite.api.studio.run_definition", args: { name }, error: () => $b.find(".axs-out").html("") }).then((r) => {
			const d = r.message || {};
			const chart = d.chart_type === "Number" ? `<div style="font-size:42px;font-weight:700;margin:10px 0">${d.number != null ? d.number : (d.series && d.series[0] && d.series[0][0]) || 0}${u.esc(d.suffix || "")}</div>`
				: d.chart_type === "Table only" ? "" : `<div class="axs-chart"></div>`;
			const rt = d.route_doctype ? (row) => row.name ? ["Form", d.route_doctype, row.name] : null : null;
			$b.find(".axs-out").html(`
				<div class="axd-card"><h4><span>${u.esc(d.title)}</span><span class="axd-muted">${__("{0} records", [d.total || 0])}</span></h4>
					${d.description ? `<div class="axd-muted" style="margin-bottom:8px">${u.esc(d.description)}</div>` : ""}${chart}</div>
				${u.card(__("Details"), u.table((d.columns || []).map((c) => ({ label: c.label, html: (row) => fmt(row[c.fieldname]) })), d.rows || [], rt, __("No rows.")),
					`<button class="btn btn-xs btn-default axs-csv">${__("Download CSV")}</button>`)}`);
			if (d.chart_type !== "Number" && d.chart_type !== "Table only") {
				const ds = (d.series || []).map((v, i) => ({ name: (d.series_labels || [])[i] || "", values: v }));
				u.chart($b.find(".axs-chart")[0], d.chart_type === "Donut" ? "donut" : "bar", d.labels || [], ds, { height: 260 });
			}
			$b.find(".axs-csv").on("click", () => csv(d));
			u.bind($b.find(".axs-out"));
		});
	}
	function fmt(v) {
		if (v == null) return "";
		if (typeof v === "string" && /^\d{4}-\d{2}-\d{2}/.test(v)) return u.esc(frappe.datetime.str_to_user(v));
		return u.esc(typeof v === "string" ? __(v) : v);
	}
	function csv(d) {
		const cols = d.columns || [];
		const rows = [cols.map((c) => c.label)].concat((d.rows || []).map((r) => cols.map((c) => r[c.fieldname] == null ? "" : r[c.fieldname])));
		frappe.tools.downloadify(rows, null, (d.title || "report").replace(/[^\w؀-ۿ -]+/g, ""));
	}
	function builder() {
		const dlg = new frappe.ui.Dialog({ title: __("New report"), size: "large", fields: [
			{ fieldname: "report_title", label: __("Report Title"), fieldtype: "Data", reqd: 1 },
			{ fieldname: "source_doctype", label: __("Source Doctype"), fieldtype: "Select", reqd: 1, options: [], change: () => fields() },
			{ fieldtype: "Column Break" },
			{ fieldname: "category", label: __("Category"), fieldtype: "Select", options: ["General", "Risk", "Compliance", "Privacy", "SAMA", "Incidents", "Assets", "Policies", "Vendors", "Delivery"].map((v) => ({ value: v, label: __(v) })), default: "General" },
			{ fieldname: "chart_type", label: __("Chart"), fieldtype: "Select", options: ["Bar", "Donut", "Table only"].map((v) => ({ value: v, label: __(v) })), default: "Bar" },
			{ fieldtype: "Section Break" },
			{ fieldname: "group_by", label: __("Group By Field"), fieldtype: "Select", options: [] },
			{ fieldname: "aggregate", label: __("Aggregate"), fieldtype: "Select", options: ["Count", "Sum", "Average"].map((v) => ({ value: v, label: __(v) })), default: "Count" },
			{ fieldtype: "Column Break" },
			{ fieldname: "aggregate_field", label: __("Aggregate Field"), fieldtype: "Select", options: [], depends_on: "eval:doc.aggregate!=='Count'" },
			{ fieldname: "filters_json", label: __("Filters (JSON)"), fieldtype: "Code", options: "JSON", description: __("Frappe filter list, e.g. [[\"status\",\"in\",[\"Open\",\"Monitoring\"]]]") },
			{ fieldtype: "Section Break" },
			{ fieldname: "description", label: __("Description"), fieldtype: "Small Text" },
		], primary_action_label: __("Save and run"), primary_action(v) {
			frappe.call("alphax_grc_suite.api.studio.create_definition", v).then((r) => { dlg.hide(); st.current = r.message; list(); run(r.message); });
		} });
		frappe.call("alphax_grc_suite.api.studio.doctypes").then((r) => {
			dlg.set_df_property("source_doctype", "options", [""].concat((r.message || []).map((x) => ({ value: x, label: __(x) }))));
		});
		function fields() {
			const dt = dlg.get_value("source_doctype");
			if (!dt) return;
			frappe.call("alphax_grc_suite.api.studio.field_options", { doctype: dt }).then((r) => {
				const m = r.message || {};
				dlg.set_df_property("group_by", "options", [{ value: "", label: __("(none)") }].concat((m.groupable || []).map((f) => ({ value: f.fieldname, label: f.label }))));
				dlg.set_df_property("aggregate_field", "options", [""].concat((m.numeric || []).map((f) => ({ value: f.fieldname, label: f.label }))));
			});
		}
		dlg.show();
	}
	list();
};
