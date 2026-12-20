frappe.ui.form.on("GRC Agent Run", {
	refresh(frm) {
		const pending = (frm.doc.steps || []).filter((s) => s.status === "Pending Approval");
		if (!pending.length) return;
		frm.dashboard.set_headline(__("{0} step(s) are waiting for your decision.", [pending.length]), "orange");
		const decide = (approve) => {
			const d = new frappe.ui.Dialog({
				title: approve ? __("Approve steps") : __("Reject steps"),
				fields: [
					{ fieldname: "steps", fieldtype: "MultiCheck", label: __("Steps"), reqd: 1,
						options: pending.map((s) => ({ label: `#${s.seq} ${s.detail}`, value: s.name, checked: 1 })) },
					...(approve ? [] : [{ fieldname: "note", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }]),
				],
				primary_action_label: approve ? __("Approve") : __("Reject"),
				primary_action(v) {
					d.hide();
					(v.steps || []).reduce((p, s) => p.then(() => frappe.call("alphax_grc_suite.grc_automation.doctype.grc_agent_run.grc_agent_run.decide",
						{ run: frm.doc.name, step: s, approve: approve ? 1 : 0, note: v.note })), Promise.resolve()).then(() => frm.reload_doc());
				},
			});
			d.show();
		};
		frm.add_custom_button(__("Approve Steps"), () => decide(true)).addClass("btn-primary");
		frm.add_custom_button(__("Reject Steps"), () => decide(false));
	},
});
