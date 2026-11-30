frappe.ui.form.on("GRC Emerging Risk", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.status === "Watching") {
			frm.add_custom_button(__("Escalate to Risk Register"), () => {
				const d = new frappe.ui.Dialog({
					title: __("Add to the risk register"),
					fields: [
						{ fieldname: "risk_owner", label: __("Risk Owner"), fieldtype: "Link", options: "User", reqd: 1, default: frm.doc.watch_owner },
						{ fieldname: "likelihood", label: __("Likelihood"), fieldtype: "Link", options: "GRC Likelihood Level", description: __("Blank = from the time horizon") },
						{ fieldname: "impact", label: __("Impact"), fieldtype: "Link", options: "GRC Impact Level", description: __("Blank = from potential impact") },
					],
					primary_action_label: __("Escalate"),
					primary_action(v) { frm.call("escalate", v).then((r) => { d.hide(); frm.reload_doc(); frappe.set_route("Form", "GRC Risk", r.message); }); },
				});
				d.show();
			}).addClass("btn-primary");
			frm.add_custom_button(__("Mark Reviewed"), () => frm.call("mark_reviewed").then(() => frm.reload_doc()));
		}
		if (frm.doc.watch_score) {
			const c = frm.doc.watch_score >= 60 ? "red" : frm.doc.watch_score >= 30 ? "orange" : "green";
			frm.dashboard.add_indicator(__("Watch priority {0}", [frm.doc.watch_score]), c);
		}
	},
});
