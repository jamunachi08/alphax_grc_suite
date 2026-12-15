frappe.pages["grc-consultant-inbox"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Consultant Cockpit"), single_column: true });
	axg.ui.css();
	const st = { consultant: null, closed: 0 };
	const $b = $(`<div class="axd"></div>`).appendTo(page.main);
	const cf = page.add_field({ fieldname: "consultant", label: __("Consultant"), fieldtype: "Link", options: "User",
		change: () => { st.consultant = cf.get_value(); load(); } });
	page.add_field({ fieldname: "mine", label: __("Only mine"), fieldtype: "Check",
		change: function () { st.consultant = this.get_value() ? frappe.session.user : cf.get_value(); load(); } });
	page.add_field({ fieldname: "closed", label: __("Include closed"), fieldtype: "Check", change: function () { st.closed = this.get_value(); load(); } });
	page.set_primary_action(__("New Engagement"), () => frappe.new_doc("GRC Engagement"), "add");
	page.add_inner_button(__("Refresh"), () => load());

	function load() {
		frappe.call("alphax_grc_suite.api.dashboards.consultant_cockpit", { consultant: st.consultant, include_closed: st.closed })
			.then((r) => render(r.message || {}));
	}
	function render(d) {
		const u = axg.ui, s = d.summary || {};
		const tone = { green: "green", orange: "orange", red: "red" };
		$b.html(`
			<div class="axd-kpis">
				${u.kpi(__("Active engagements"), s.active || 0, { route: ["List", "GRC Engagement", { engagement_status: "Active" }] })}
				${u.kpi(__("Phase overdue"), s.overdue || 0, { tone: s.overdue ? "red" : "", route: ["List", "GRC Engagement", { is_overdue: 1 }] })}
				${u.kpi(__("With blockers"), s.blocked || 0, { tone: s.blocked ? "orange" : "" })}
				${u.kpi(__("At risk"), s.at_risk || 0, { tone: s.at_risk ? "red" : "green" })}
			</div>
			<div class="axd-row">
				<div class="axd-card"><h4><span>${__("Engagements by phase")}</span></h4><div class="axc-phase"></div></div>
				<div class="axd-card"><h4><span>${__("Engagements by type")}</span></h4><div class="axc-type"></div></div>
			</div>
			${u.card(__("Engagements"), u.table([
				{ label: __("Engagement"), html: (r) => `<b>${u.esc(r.engagement_title || r.name)}</b><div class="axd-muted">${u.esc(r.client || "")} · ${u.esc(__(r.engagement_type || ""))}</div>` },
				{ label: __("Phase"), html: (r) => `${r.current_phase_number ? r.current_phase_number + ". " : ""}${u.esc(r.current_phase_label || __("Not started"))}${r.is_overdue ? " " + u.pill(__("Overdue"), "red") : ""}` },
				{ label: __("Progress"), html: (r) => `<div style="display:flex;gap:6px;align-items:center">${u.bar(r.phase_progress_pct)}<span>${Math.round(r.phase_progress_pct || 0)}%</span></div>` },
				{ label: __("Days in phase"), field: "days_in_current_phase", num: 1 },
				{ label: __("Blockers"), field: "blocking_issues_count", num: 1 },
				{ label: __("Overdue tasks"), field: "tasks_overdue_count", num: 1 },
				{ label: __("High risks"), field: "high_risks_count", num: 1 },
				{ label: __("Health"), html: (r) => u.pill(r.health, tone[r.health_band]) },
				{ label: "", html: (r) => r.engagement_status === "Active" ? `<button class="btn btn-xs btn-default axc-adv" data-name="${u.esc(r.name)}">${__("Advance")}</button>` : "" },
			], d.engagements, (r) => ["Form", "GRC Engagement", r.name], __("No engagements match.")))}
			${u.card(__("Overdue implementation tasks"), u.table([
				{ label: __("Task"), field: "task_title" }, { label: __("Engagement"), field: "engagement" },
				{ label: __("Owner"), html: (r) => u.esc(r.assigned_to ? frappe.user.full_name(r.assigned_to) : "") },
				{ label: __("Due"), html: (r) => u.esc(frappe.datetime.str_to_user(r.due_date)) }, { label: __("Status"), html: (r) => u.esc(__(r.status)) },
			], d.overdue_tasks, (r) => ["Form", "GRC Implementation Task", r.name], __("No overdue tasks.")))}
		`);
		const ph = d.by_phase || {}, ty = d.by_type || {};
		u.chart($b.find(".axc-phase")[0], "bar", Object.keys(ph), [{ name: __("Engagements"), values: Object.values(ph) }]);
		u.chart($b.find(".axc-type")[0], "donut", Object.keys(ty).map((x) => __(x)), [{ values: Object.values(ty) }]);
		$b.find(".axc-adv").on("click", function () {
			const name = $(this).data("name");
			frappe.call("alphax_grc_suite.grc_consulting.doctype.grc_engagement.grc_engagement.get_engagement_blockers", { engagement_name: name }).then((r) => {
				const bl = (r.message && (r.message.blockers || r.message)) || [];
				if (Array.isArray(bl) && bl.length) {
					frappe.msgprint({ title: __("Cannot advance"), indicator: "red",
						message: __("Cannot advance — these blockers must be resolved first:") + "<ul>" + bl.map((x) => `<li>${u.esc(x.message || x.title || x)}</li>`).join("") + "</ul>" });
					return;
				}
				frappe.confirm(__("Advance {0} to the next phase?", [name]), () =>
					frappe.call("alphax_grc_suite.grc_consulting.doctype.grc_engagement.grc_engagement.advance_engagement_phase", { engagement_name: name })
						.then(() => { frappe.show_alert({ message: __("Phase advanced"), indicator: "green" }); load(); }));
			});
		});
		u.bind($b);
	}
	load();
};
