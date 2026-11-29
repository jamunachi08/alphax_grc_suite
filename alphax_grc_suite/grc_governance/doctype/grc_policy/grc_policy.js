frappe.ui.form.on("GRC Policy", {
	refresh(frm) {
		if (frm.is_new()) return;
		const act = (label, method, confirm) => frm.add_custom_button(label, () => {
			const go = () => frm.call(method).then(() => frm.reload_doc());
			confirm ? frappe.confirm(confirm, go) : go();
		}, __("Lifecycle"));
		const s = frm.doc.status;
		if (s === "Draft") act(__("Submit for Review"), "submit_for_review");
		if (s === "Under Review") { act(__("Approve"), "approve"); act(__("Send back to Draft"), "reject"); }
		if (s === "Approved") act(__("Publish"), "publish", __("Publish this policy? The previous version will be retired."));
		if (s === "Published") {
			act(__("Retire"), "retire", __("Retire this policy?"));
			frm.add_custom_button(__("Request Acknowledgements"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Request acknowledgements"),
					fields: [
						{ fieldname: "target", fieldtype: "Select", label: __("Who"), options: "audience\nall\nrole\ndepartment", default: "audience",
							description: __("'audience' follows the Applies To rules on this policy") },
						{ fieldname: "role", fieldtype: "Link", options: "Role", label: __("Role"), depends_on: "eval:doc.target=='role'" },
						{ fieldname: "department", fieldtype: "Link", options: "Department", label: __("Department"), depends_on: "eval:doc.target=='department'" },
					],
					primary_action_label: __("Send"),
					primary_action(v) { frm.call("launch_acknowledgements", v).then(() => { d.hide(); frm.reload_doc(); }); },
				});
				d.show();
			}, __("Lifecycle"));
		}
		if (["Approved", "Published"].includes(s)) {
			frm.add_custom_button(__("New Version"), () => frappe.prompt(
				{ fieldname: "change_summary", fieldtype: "Small Text", label: __("What changes?"), reqd: 1 },
				(v) => frm.call("new_version", v).then((r) => frappe.set_route("Form", "GRC Policy", r.message)),
				__("Create new version")), __("Lifecycle"));
		}
		if (frm.doc.ack_total) {
			frm.dashboard.add_indicator(__("Acknowledged {0} / {1}", [frm.doc.ack_done, frm.doc.ack_total]),
				frm.doc.ack_done === frm.doc.ack_total ? "green" : "orange");
		}
	},
});
