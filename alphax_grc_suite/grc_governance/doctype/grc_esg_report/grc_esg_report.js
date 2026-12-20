frappe.ui.form.on("GRC ESG Report", {
	refresh(frm) {
		if (frm.is_new()) return;
		const call = (m) => frm.call({ method: m, doc: frm.doc, freeze: true }).then(() => frm.reload_doc());
		const st = frm.doc.status;
		if (["Draft", "In Review"].includes(st)) frm.add_custom_button(__("Verify Values"), () => call("verify_values"));
		if (st === "Draft") frm.add_custom_button(__("Submit for Review"), () => call("submit_for_review")).addClass("btn-primary");
		if (st === "In Review") frm.add_custom_button(__("Approve"), () => call("approve")).addClass("btn-primary");
		if (st === "Approved") frm.add_custom_button(__("Publish"), () => call("publish")).addClass("btn-primary");
		frm.dashboard.set_headline(__("{0}% of metrics filled", [frm.doc.completeness || 0]), frm.doc.completeness >= 100 ? "green" : "orange");
	},
});
