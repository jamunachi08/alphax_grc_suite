// Copyright (c) 2026, Neotec Integrated Solutions
frappe.ui.form.on("GRC Insight Post", {
	refresh(frm) {
		if (frm.is_new()) return;
		const url = `/grc-insights/${frm.doc.route_slug}`;
		if (frm.doc.status === "Published") {
			frm.add_custom_button(__("View on Website"), () => window.open(url, "_blank"));
			frm.add_custom_button(__("View in Arabic"), () => window.open(url + "?lang=ar", "_blank"));
		} else {
			frm.add_custom_button(__("Preview"), () => frappe.msgprint(__("Publish the post to see it on the website. Until then it is visible only here.")));
			frm.add_custom_button(__("Publish Now"), () => frm.call("publish_now").then(() => { frm.reload_doc(); frappe.show_alert({ message: __("Published"), indicator: "green" }); })).addClass("btn-primary");
			frm.add_custom_button(__("Schedule"), () => {
				const d = new frappe.ui.Dialog({ title: __("Schedule Post"), fields: [{ fieldname: "when", fieldtype: "Datetime", label: __("Publish On"), reqd: 1 }],
					primary_action_label: __("Schedule"), primary_action(v) {
						d.hide(); frm.set_value({ status: "Scheduled", publish_on: v.when }).then(() => frm.save());
					} });
				d.show();
			});
		}
		frappe.call("alphax_grc_suite.api.insights.ai_available").then((r) => {
			if (!r.message) return;
			frm.add_custom_button(__("Draft with AI"), () => {
				const d = new frappe.ui.Dialog({ title: __("Draft with AI"), fields: [{ fieldname: "brief", fieldtype: "Small Text", label: __("What should the post say?"),
					description: __("The draft replaces the summary and content in English and Arabic. Review it before publishing.") }],
					primary_action_label: __("Draft"), primary_action(v) {
						d.hide();
						frappe.call({ method: "alphax_grc_suite.api.insights.ai_draft", args: { name: frm.doc.name, brief: v.brief }, freeze: true,
							freeze_message: __("Drafting…") }).then(() => frm.reload_doc());
					} });
				d.show();
			});
		});
	},
	title(frm) {
		if (frm.is_new() && !frm.doc.author_name) frm.set_value("author_name", frappe.session.user_fullname);
	},
});
