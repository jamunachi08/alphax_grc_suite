frappe.pages["grc-nca-templates"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("NCA Templates Library"), single_column: true });
	axg.ui.css();
	const st = { client: null, kind: "", q: "", data: null };
	const $b = $(`<div class="axd"></div>`).appendTo(page.main);
	const clf = page.add_field({ fieldname: "client", label: __("Client"), fieldtype: "Link", options: "GRC Client Profile",
		change: () => { st.client = clf.get_value(); load(); } });
	page.add_field({ fieldname: "kind", label: __("Type"), fieldtype: "Select", options: ["", "Policy", "Standard", "Procedure", "Form"].map((v) => ({ value: v, label: v ? __(v) : __("All") })),
		change: function () { st.kind = this.get_value(); render(); } });
	page.add_field({ fieldname: "q", label: __("Search"), fieldtype: "Data", change: function () { st.q = (this.get_value() || "").toLowerCase(); render(); } });
	page.set_primary_action(__("Adopt selected"), () => adopt(), "check");
	page.add_inner_button(__("Refresh"), () => load());
	const ar = (frappe.boot.lang || "").startsWith("ar");

	function load() {
		frappe.call("alphax_grc_suite.api.dashboards.nca_library", { client: st.client }).then((r) => { st.data = r.message || {}; render(); });
	}
	function rows() {
		return (st.data.templates || []).filter((t) => (!st.kind || t.kind === st.kind) &&
			(!st.q || [t.template_code, t.template_name, t.template_name_ar, t.ecc_controls].join(" ").toLowerCase().includes(st.q)));
	}
	function render() {
		if (!st.data) return;
		const u = axg.ui, bk = st.data.by_kind || {};
		const list = rows();
		$b.html(`
			<div class="axd-kpis">${["Policy", "Standard", "Procedure", "Form"].map((k) => bk[k] ?
				u.kpi(__(k), `${bk[k].adopted} / ${bk[k].total}`, { tone: bk[k].adopted === bk[k].total ? "green" : "" }) : "").join("")}</div>
			<div class="axd-muted">${st.client ? __("Adoption for client {0}. Adopted templates become draft policies or ISMS register documents for that client.", [u.esc(st.client)])
				: __("No client selected: adopted templates become your own organisation's draft policies and documents.")}</div>
			${u.card(__("Templates") + ` (${list.length})`, u.table([
				{ raw_label: `<input type="checkbox" class="axn-all" aria-label="${__("Select all")}">`, html: (t) => t.adopted ? u.pill(__("Adopted"), "green") : `<input type="checkbox" class="axn-sel" data-kind="${u.esc(t.kind)}" data-code="${u.esc(t.template_code)}">` },
				{ label: __("Code"), field: "template_code" },
				{ label: __("Template"), html: (t) => u.esc((ar && t.template_name_ar) || t.template_name) },
				{ label: __("Type"), html: (t) => u.esc(__(t.kind)) },
				{ label: __("ECC controls"), field: "ecc_controls" },
				{ label: "", html: (t) => t.adopted ? "" : `<button class="btn btn-xs btn-default axn-one" data-kind="${u.esc(t.kind)}" data-code="${u.esc(t.template_code)}">${__("Adopt")}</button>` },
			], list, null, __("No templates match.")))}
		`);
		$b.find(".axn-all").on("change", function () { $b.find(".axn-sel").prop("checked", this.checked); });
		$b.find(".axn-one").on("click", function () { adopt([{ kind: $(this).data("kind"), code: $(this).data("code") }]); });
	}
	function adopt(sel) {
		sel = sel || $b.find(".axn-sel:checked").map(function () { return { kind: $(this).data("kind"), code: $(this).data("code") }; }).get();
		if (!sel.length) { frappe.show_alert({ message: __("Select templates first."), indicator: "orange" }); return; }
		const groups = {};
		sel.forEach((s) => (groups[s.kind] = groups[s.kind] || []).push(s.code));
		Promise.all(Object.entries(groups).map(([kind, codes]) => frappe.call("alphax_grc_suite.consulting.nca_templates.bulk_adopt",
			{ kind, template_codes: codes, client: st.client }))).then((res) => {
			const made = res.reduce((a, r) => a + ((r.message && r.message.created) || []).length, 0);
			const errs = res.reduce((a, r) => a.concat((r.message && r.message.errors) || []), []);
			frappe.show_alert({ message: __("{0} documents created", [made]), indicator: errs.length ? "orange" : "green" });
			if (errs.length) frappe.msgprint(errs.map((e) => `${axg.ui.esc(e.code)}: ${axg.ui.esc(e.error)}`).join("<br>"));
			load();
		});
	}
	load();
};
