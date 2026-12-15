frappe.ui.form.on("GRC Finding", {
	refresh(frm) {
		if (frm.doc.is_draft_observation)
			frm.dashboard.set_headline(`<span class="indicator orange">${__("Draft observation: confirm with the auditee, then untick 'Draft Observation'.")}</span>`);
	},
});
