frappe.ui.form.on("GRC Board Resolution", {
	refresh(frm) {
		if (frm.is_new()) return;
		const st = frm.doc.status;
		const call = (m, args) => frm.call({ method: m, doc: frm.doc, args, freeze: true }).then(() => frm.reload_doc());
		if (st === "Draft") frm.add_custom_button(__("Open for Voting"), () => call("open_voting")).addClass("btn-primary");
		const mine = (frm.doc.votes || []).find((v) => v.user === frappe.session.user);
		if (st === "Open for Voting" && mine && !mine.vote)
			frm.add_custom_button(__("Cast My Vote"), () => frappe.prompt([
				{ fieldname: "vote", fieldtype: "Select", label: __("Vote"), options: "For\nAgainst\nAbstain", reqd: 1 },
				{ fieldname: "conflict", fieldtype: "Check", label: __("I have a conflict of interest (records an abstention)") },
				{ fieldname: "comment", fieldtype: "Small Text", label: __("Comment or conflict details") },
			], (v) => call("cast_vote", v), __("Cast My Vote"))).addClass("btn-primary");
		if (st === "Open for Voting") frm.add_custom_button(__("Close Voting"), () => frappe.confirm(__("Close voting and record the result?"), () => call("close_voting")), __("More"));
		if (["Draft", "Open for Voting"].includes(st)) frm.add_custom_button(__("Withdraw"), () => frappe.confirm(__("Withdraw this resolution?"), () => call("withdraw")), __("More"));
	},
});
