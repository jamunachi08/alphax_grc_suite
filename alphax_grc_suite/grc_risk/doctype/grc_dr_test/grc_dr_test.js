frappe.ui.form.on("GRC DR Test", {
	refresh(frm) {
		if (frm.doc.result) frm.dashboard.add_indicator(__("Result: {0}", [__(frm.doc.result)]),
			{ Pass: "green", Partial: "orange", Fail: "red" }[frm.doc.result]);
	},
});
