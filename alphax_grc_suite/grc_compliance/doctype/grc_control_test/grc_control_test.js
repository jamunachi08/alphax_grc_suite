frappe.ui.form.on("GRC Control Test", {
	refresh(frm) {
		if (frm.doc.docstatus === 0 && !frm.is_new() && frm.doc.population_file) {
			frm.add_custom_button(__("Generate Sample"), () => frappe.prompt([
				{ fieldname: "size", fieldtype: "Int", label: __("Sample size (blank = suggested)") },
				{ fieldname: "seed", fieldtype: "Data", label: __("Seed (blank = new random seed)") },
			], (v) => frm.call("generate_sample", v).then((r) => {
				const m = r.message;
				frappe.msgprint(__("Selected {0} of {1} items using seed {2} (key column: {3}).", [m.sample, m.population, m.seed, m.key]));
				frm.reload_doc();
			}), __("Draw a reproducible sample")));
		}
		if (frm.doc.samples && frm.doc.samples.length) {
			const ex = frm.doc.samples.filter((r) => r.result === "Exception").length;
			const open = frm.doc.samples.filter((r) => r.result === "Not Tested").length;
			frm.dashboard.add_indicator(__("Sample {0} · exceptions {1} · untested {2}", [frm.doc.samples.length, ex, open]), ex ? "orange" : open ? "blue" : "green");
		}
	},
});
