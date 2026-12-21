frappe.ui.form.on("GRC AI Eval Run", {
	refresh(frm) {
		const tone = { Passed: "green", Failed: "red", Error: "red", Running: "blue", Queued: "gray" }[frm.doc.status] || "gray";
		frm.dashboard.set_headline(`<span class="indicator ${tone}">${__(frm.doc.status)}${frm.doc.total ? " · " + __("{0} of {1} cases passed, score {2}% (pass mark {3}%)",
			[frm.doc.passed_count || 0, frm.doc.total, frm.doc.score || 0, frm.doc.threshold || 0]) : ""}</span>`);
		if (["Queued", "Running"].includes(frm.doc.status)) setTimeout(() => frm.reload_doc(), 5000);
	},
});
