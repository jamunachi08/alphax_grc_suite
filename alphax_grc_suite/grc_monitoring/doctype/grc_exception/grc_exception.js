frappe.ui.form.on("GRC Exception", {
	refresh(frm) {
		const c = { Active: "green", Pending: "orange", Expired: "gray", Rejected: "red" }[frm.doc.status];
		if (c) frm.dashboard.add_indicator(__(frm.doc.status), c);
		if (frm.doc.suppressed_count) frm.dashboard.add_indicator(__("{0} violations suppressed last run", [frm.doc.suppressed_count]), "blue");
	},
});
