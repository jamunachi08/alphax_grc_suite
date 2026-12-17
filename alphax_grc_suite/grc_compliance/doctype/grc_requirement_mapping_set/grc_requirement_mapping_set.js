// Copyright (c) 2026, Neotec Integrated Solutions
frappe.ui.form.on("GRC Requirement Mapping Set", {
	setup(frm) {
		frm.set_query("source_requirement", "mappings", () => ({ filters: { framework: frm.doc.source_framework, is_group: 0 } }));
		frm.set_query("target_requirement", "mappings", () => ({ filters: { framework: frm.doc.target_framework, is_group: 0 } }));
	},
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Suggest from Shared Controls"), () =>
			frm.call("suggest_from_controls").then((r) => { frm.reload_doc(); frappe.show_alert(__("{0} mapping(s) suggested", [r.message])); }),
			__("Mappings"));
		frm.add_custom_button(__("Import CSV"), () => {
			new frappe.ui.FileUploader({
				restrictions: { allowed_file_types: [".csv"] },
				on_success(file) {
					frappe.confirm(__("Replace the existing mappings? Choose No to add to them."),
						() => go(1), () => go(0));
					function go(replace) {
						frm.call("import_csv", { file_url: file.file_url, replace }).then((r) => {
							frm.reload_doc();
							frappe.msgprint(__("{0} added, {1} line(s) skipped", [r.message.added, r.message.skipped]));
						});
					}
				},
			});
		}, __("Mappings"));
		frm.add_custom_button(__("Project an Assessment"), () => {
			const d = new frappe.ui.Dialog({
				title: __("Project results onto {0}", [frm.doc.target_framework]),
				fields: [
					{ fieldname: "source_assessment", fieldtype: "Link", options: "GRC Assessment", label: __("Source Assessment"), reqd: 1,
						get_query: () => ({ filters: { framework: frm.doc.source_framework } }) },
					{ fieldname: "target_assessment", fieldtype: "Link", options: "GRC Assessment", label: __("Target Assessment"),
						description: __("Leave empty to create a new assessment"),
						get_query: () => ({ filters: { framework: frm.doc.target_framework } }) },
					{ fieldname: "overwrite", fieldtype: "Check", label: __("Overwrite results already entered") },
				],
				primary_action_label: __("Project"),
				primary_action(v) {
					d.hide();
					frm.call("project", v).then((r) => {
						const m = r.message;
						frappe.msgprint({ title: __("Projection done"), indicator: "green",
							message: __("{0} updated, {1} kept, {2} with no mapping.", [m.updated, m.kept, m.unmapped]) +
								` <a href="/app/grc-assessment/${m.target_assessment}">${m.target_assessment}</a>` });
						frm.reload_doc();
					});
				},
			});
			d.show();
		});
	},
});
