frappe.ui.form.on("GRC Audit Analytic", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Run Test"), () => frm.save().then(() =>
			alphax_grc.call("alphax_grc_suite.internal_audit.analytics.run_analytic", { name: frm.doc.name })
				.then((m) => { frappe.msgprint(__("Population {0}, exceptions {1} ({2}%). {3}", [m.population, m.exceptions, m.rate, m.conformity || ""])
					+ (m.draft_observation ? "<br>" + __("Draft observation {0} is ready for review.", [`<a href="/app/grc-finding/${m.draft_observation}">${m.draft_observation}</a>`]) : "")); frm.reload_doc(); }))).addClass("btn-primary");
		alphax_grc.ai.add(frm, "Build Filters from Question", "analytic_filters", {
			apply: (data, f) => {
				if (data.population_filters) f.set_value("population_filters", JSON.stringify(data.population_filters, null, 1));
				if (data.exception_filters) f.set_value("exception_filters", JSON.stringify(data.exception_filters, null, 1));
				if (data.date_field) f.set_value("date_field", data.date_field);
				if (data.amount_field) f.set_value("amount_field", data.amount_field);
				frappe.msgprint(__("Filters drafted. Check them before running: ") + frappe.utils.escape_html(data.explanation || ""));
			},
		});
	},
});
