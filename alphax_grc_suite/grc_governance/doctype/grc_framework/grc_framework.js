frappe.ui.form.on("GRC Framework", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Requirements"), () => frappe.set_route("List", "GRC Requirement", { framework: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Coverage report"), () => frappe.set_route("query-report", "GRC Framework Coverage", { framework: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Import Requirements"), () => {
			new frappe.ui.FileUploader({
				allow_multiple: false,
				restrictions: { allowed_file_types: [".csv", ".xlsx"] },
				on_success(file) {
					frappe.call({
						method: "alphax_grc_suite.api.importer.import_requirements",
						args: { framework: frm.doc.name, file_url: file.file_url },
						freeze: true,
						callback: (r) => { frappe.msgprint(__("Created {0}, updated {1}.", [r.message.created, r.message.updated])); frm.reload_doc(); },
					});
				},
			});
		}, __("Actions"));
		frm.add_custom_button(__("New Assessment"), () => frappe.new_doc("GRC Assessment", { framework: frm.doc.name, title: frm.doc.title }), __("Actions"));
		frappe.call("alphax_grc_suite.api.cockpit.readiness", { framework: frm.doc.name }).then((r) => {
			const p = r.message;
			frm.dashboard.add_indicator(__("Readiness {0}%", [p.score]), p.score >= 80 ? "green" : p.score >= 50 ? "orange" : "red");
			frm.dashboard.add_comment(__("Assessment {0}% · Evidence {1}% · Findings {2}% · Policies {3}% · {4} mapped controls",
				[p.parts.assessment, p.parts.evidence, p.parts.findings, p.parts.policies, p.mapped_controls]), "blue", true);
		});
	},
});

// v2.5: open this framework on the Framework Dashboard
frappe.ui.form.on('GRC Framework', {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__('Framework Dashboard'), () => {
			frappe.route_options = { framework: frm.doc.name };
			frappe.set_route('grc-framework-dashboard');
		});
	},
});
