frappe.ui.form.on("GRC Board Meeting", {
	refresh(frm) {
		if (frm.is_new()) return;
		const act = (m, label, primary) => { const b = frm.add_custom_button(label, () => frm.call({ method: m, doc: frm.doc, freeze: true }).then(() => frm.reload_doc())); if (primary) b.addClass("btn-primary"); };
		const st = frm.doc.status;
		if (st === "Planned") act("publish_agenda", __("Publish Agenda and Board Pack"), true);
		if (["Planned", "Agenda Published"].includes(st)) { act("mark_held", __("Mark as Held"), st === "Agenda Published"); act("refresh_pack", __("Refresh Board Pack")); }
		if (st === "Held") act("approve_minutes", __("Approve Minutes"), true);
		if (["Planned", "Agenda Published"].includes(st)) frm.add_custom_button(__("Cancel Meeting"), () => frappe.confirm(__("Cancel this meeting?"), () => frm.call({ method: "cancel_meeting", doc: frm.doc }).then(() => frm.reload_doc())), __("More"));
		frm.add_custom_button(__("New Resolution"), () => frappe.new_doc("GRC Board Resolution", { board: frm.doc.board, meeting: frm.doc.name }), __("Create"));
		frm.dashboard.set_headline(frm.doc.quorum_met ? __("Quorum met: {0}", [frm.doc.attendance_summary]) : __("Quorum not met yet: {0}", [frm.doc.attendance_summary || ""]), frm.doc.quorum_met ? "green" : "orange");
	},
});
