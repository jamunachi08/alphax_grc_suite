frappe.pages["grc-aramco-ccc"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Aramco CCC"), single_column: true });
	axg.ui.css();
	const st = { client: null };
	const $b = $(`<div class="axd"></div>`).appendTo(page.main);
	const clf = page.add_field({ fieldname: "client", label: __("Client"), fieldtype: "Link", options: "GRC Client Profile",
		change: () => { st.client = clf.get_value(); load(); } });
	page.set_primary_action(__("New CCC Engagement"), () => frappe.new_doc("GRC Aramco CCC Engagement", { client: st.client }), "add");
	page.add_inner_button(__("Refresh"), () => load());
	page.add_menu_item(__("SACS-002 controls"), () => frappe.set_route("List", "GRC Aramco SACS002 Control"));
	page.add_menu_item(__("Accredited audit firms"), () => frappe.set_route("List", "GRC Aramco Audit Firm"));
	page.add_menu_item(__("Third-party profiles"), () => frappe.set_route("List", "GRC Aramco Third Party Profile"));

	function load() { frappe.call("alphax_grc_suite.api.dashboards.aramco_dashboard", { client: st.client }).then((r) => render(r.message || {})); }
	function render(d) {
		const u = axg.ui, s = d.summary || {};
		const days = (c) => c.days_to_expiry == null ? "" : c.days_to_expiry < 0 ? u.pill(__("Expired"), "red")
			: u.pill(__("{0} days", [c.days_to_expiry]), c.days_to_expiry <= 30 ? "red" : c.days_to_expiry <= 90 ? "orange" : c.days_to_expiry <= 180 ? "blue" : "green");
		$b.html(`
			<div class="axd-kpis">
				${u.kpi(__("CCC engagements"), s.engagements || 0, { route: ["List", "GRC Aramco CCC Engagement"] })}
				${u.kpi(__("Active certificates"), s.active_certs || 0, { tone: "green", route: ["List", "GRC Aramco Certificate"] })}
				${u.kpi(__("Expiring in 90 days"), s.expiring_90 || 0, { tone: s.expiring_90 ? "orange" : "" })}
				${u.kpi(__("Expired"), s.expired || 0, { tone: s.expired ? "red" : "" })}
				${u.kpi(__("Open incident notifications"), s.open_incidents || 0, { route: ["List", "GRC Aramco Incident Notification"] })}
				${u.kpi(__("Updates overdue"), s.updates_overdue || 0, { tone: s.updates_overdue ? "red" : "" })}
			</div>
			<div class="axd-row">
				<div class="axd-card"><h4><span>${__("Engagements by stage")}</span></h4><div class="axa-stage"></div></div>
				<div class="axd-card"><h4><span>${__("Control assessments")}</span></h4><div class="axa-ctl"></div></div>
			</div>
			${u.card(__("Certificates and renewals"), u.table([
				{ label: __("Certificate"), html: (c) => `<b>${u.esc(c.certificate_number || c.name)}</b><div class="axd-muted">${u.esc(c.third_party_profile || "")}</div>` },
				{ label: __("Client"), field: "client" }, { label: __("Tier"), html: (c) => u.esc(__(c.service_class_tier || "")) },
				{ label: __("Expiry"), html: (c) => u.esc(c.expiry_date ? frappe.datetime.str_to_user(c.expiry_date) : "") },
				{ label: __("Time left"), html: days }, { label: __("Status"), html: (c) => u.esc(__(c.status || "")) },
				{ label: __("Renewal"), html: (c) => u.esc(__(c.renewal_status || "Not Started")) },
			], d.certificates, (c) => ["Form", "GRC Aramco Certificate", c.name], __("No certificates yet.")))}
			${u.card(__("Engagements"), u.table([
				{ label: __("Engagement"), html: (e) => `<b>${u.esc(e.engagement_title || e.name)}</b><div class="axd-muted">${u.esc(e.third_party_profile || "")}</div>` },
				{ label: __("Client"), field: "client" }, { label: __("Stage"), html: (e) => u.esc(__(e.engagement_status || "")) },
				{ label: __("Compliance %"), html: (e) => `<div style="display:flex;gap:6px;align-items:center">${u.bar(e.compliance_percentage)}<span>${Math.round(e.compliance_percentage || 0)}%</span></div>` },
				{ label: __("Audit date"), html: (e) => u.esc(e.audit_scheduled_date ? frappe.datetime.str_to_user(e.audit_scheduled_date) : "") },
				{ label: __("Open audit findings"), field: "audit_findings_open", num: 1 },
			], d.engagements, (e) => ["Form", "GRC Aramco CCC Engagement", e.name], __("No CCC engagements yet.")))}
			${u.card(__("Incident notifications to Aramco"), u.table([
				{ label: __("Incident"), field: "incident_title" }, { label: __("Client"), field: "client" },
				{ label: __("Status"), html: (i) => u.esc(__(i.notification_status || "")) },
				{ label: __("Next update due"), html: (i) => (i.next_update_due_on ? u.esc(frappe.datetime.str_to_user(i.next_update_due_on)) : "") + (i.update_overdue ? " " + u.pill(__("Overdue"), "red") : "") },
			], d.incidents, (i) => ["Form", "GRC Aramco Incident Notification", i.name], __("No open incident notifications.")))}
		`);
		const sg = d.stages || {}, cs = d.control_status || {};
		u.chart($b.find(".axa-stage")[0], "bar", Object.keys(sg).map((x) => __(x)), [{ name: __("Engagements"), values: Object.values(sg) }]);
		u.chart($b.find(".axa-ctl")[0], "donut", Object.keys(cs).map((x) => __(x)), [{ values: Object.values(cs) }]);
		u.bind($b);
	}
	load();
};
