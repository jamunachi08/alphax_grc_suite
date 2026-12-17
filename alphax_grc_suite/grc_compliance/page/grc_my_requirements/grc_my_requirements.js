frappe.pages["grc-my-requirements"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("My Requirements"), single_column: true });
	axg.ui.css();
	const st = { include_answered: 0 };
	const $b = $(`<div class="axd"></div>`).appendTo(page.main);
	const inc = page.add_field({ fieldname: "inc", label: __("Include answered"), fieldtype: "Check",
		change: () => { st.include_answered = inc.get_value() ? 1 : 0; load(); } });
	page.set_primary_action(__("Refresh"), () => load(), "refresh");
	const STAT = ["Implemented", "Partially Implemented", "Not Implemented", "Not Applicable"];
	const TONE = { Implemented: "green", "Partially Implemented": "orange", "Not Implemented": "red", "Not Applicable": "gray", "Not Assessed": "gray" };

	function load() {
		frappe.call("alphax_grc_suite.api.assignments.my_requirements", { include_answered: st.include_answered }).then((r) => render(r.message || []));
	}
	function render(rows) {
		const u = axg.ui;
		const overdue = rows.filter((x) => x.overdue && !x.answered_on).length;
		const open = rows.filter((x) => !x.answered_on).length;
		const groups = {};
		rows.forEach((x) => (groups[x.parent] = groups[x.parent] || { title: x.assessment_title, framework: x.framework, items: [] }).items.push(x));
		$b.html(`
			<div class="axd-kpis">
				${u.kpi(__("Waiting for my answer"), open, { tone: open ? "orange" : "green" })}
				${u.kpi(__("Overdue"), overdue, { tone: overdue ? "red" : "green" })}
				${u.kpi(__("Assessments"), Object.keys(groups).length)}
			</div>
			${rows.length ? "" : `<div class="axd-card axd-empty">${__("No requirements are assigned to you.")}</div>`}
			${Object.entries(groups).map(([name, g]) => u.card(g.title, g.items.map((x) => `
				<div class="axr-item" data-item="${u.esc(x.name)}" style="border-top:1px solid var(--border-color);padding:10px 0">
					<div style="display:flex;justify-content:space-between;gap:8px;flex-wrap:wrap">
						<div><b>${u.esc(x.ref_id || "")}</b> ${u.esc(x.requirement_title || x.requirement)}</div>
						<div>${u.pill(__(x.status || "Not Assessed"), TONE[x.status || "Not Assessed"])}
							${x.answer_due ? u.pill(__("Due {0}", [frappe.datetime.str_to_user(x.answer_due)]), x.overdue && !x.answered_on ? "red" : "gray") : ""}</div>
					</div>
					${x.guidance ? `<div class="axd-muted small" style="margin-top:4px">${u.esc(x.guidance).slice(0, 400)}</div>` : ""}
					${x.evidence_hint ? `<div class="axd-muted small">${__("Evidence")}: ${u.esc(x.evidence_hint)}</div>` : ""}
					<div class="axd-muted small">${__("Controls")}: ${u.esc(x.mapped_controls || __("None"))} · ${__("Evidence")}: ${x.evidence_count || 0}</div>
					<button class="btn btn-xs btn-default axr-answer" style="margin-top:6px">${x.answered_on ? __("Change Answer") : __("Answer")}</button>
				</div>`).join(""),
				`<a href="/app/grc-assessment/${encodeURIComponent(name)}" class="small">${u.esc(g.framework || "")}</a>`)).join("")}
		`);
		$b.find(".axr-answer").on("click", function () {
			const id = $(this).closest(".axr-item").data("item");
			ask(rows.find((x) => x.name === id));
		});
	}
	function ask(x) {
		const d = new frappe.ui.Dialog({
			title: `${x.ref_id || ""} ${x.requirement_title || ""}`.trim(),
			fields: [
				{ fieldname: "status", fieldtype: "Select", label: __("Answer"), reqd: 1, options: STAT.map((s) => ({ value: s, label: __(s) })),
					default: STAT.includes(x.status) ? x.status : "" },
				{ fieldname: "justification", fieldtype: "Small Text", label: __("Explanation"), default: x.justification || "",
					description: __("Required unless fully implemented") },
				{ fieldname: "evidence_url", fieldtype: "Attach", label: __("Attach Evidence") },
			],
			primary_action_label: __("Submit"),
			primary_action(v) {
				frappe.call("alphax_grc_suite.api.assignments.answer", Object.assign({ item: x.name }, v)).then(() => {
					d.hide(); frappe.show_alert({ message: __("Answer saved"), indicator: "green" }); load();
				});
			},
		});
		d.show();
	}
	load();
};
