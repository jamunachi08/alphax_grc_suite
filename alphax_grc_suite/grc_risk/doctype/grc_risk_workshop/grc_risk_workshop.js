frappe.ui.form.on("GRC Risk Workshop", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Add Candidates from Risk Library"), () => {
			const d = new frappe.ui.Dialog({
				title: __("Start from the risk library"),
				fields: [
					{ fieldname: "applies_to", label: __("Typical For"), fieldtype: "Select",
						options: "\nCloud & SaaS\nERP & Finance\nIT Infrastructure\nPeople\nThird Parties\nPrivacy\nAI" },
					{ fieldname: "category", label: __("Category"), fieldtype: "Link", options: "GRC Risk Category" },
				],
				primary_action_label: __("Add"),
				primary_action(v) { frm.call("add_from_library", v).then((r) => { d.hide(); frm.reload_doc(); frappe.show_alert(__("{0} candidates added", [r.message])); }); },
			});
			d.show();
		}, __("Workshop"));
		const pending = (frm.doc.candidates || []).filter((c) => !c.created_risk && ["Create Risk", "Merge with Existing"].includes(c.decision)).length;
		if (pending) {
			frm.add_custom_button(__("Apply Decisions ({0})", [pending]), () => frm.call("create_risks").then((r) => {
				const m = r.message;
				frappe.msgprint(__("{0} risks created, {1} merged.", [m.created.length, m.merged]) +
					(m.skipped.length ? "<br>" + __("Set likelihood and impact first for: {0}", [m.skipped.join(", ")]) : ""));
				frm.reload_doc();
			})).addClass("btn-primary");
		}
	},
});
frappe.ui.form.on("GRC Workshop Risk", {
	decision(frm, cdt, cdn) {
		const row = locals[cdt][cdn];
		if (row.decision === "Create Risk" && !row.proposed_owner) frappe.model.set_value(cdt, cdn, "proposed_owner", frm.doc.facilitator);
	},
});
