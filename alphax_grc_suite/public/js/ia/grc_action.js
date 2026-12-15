frappe.ui.form.on("GRC Action", {
	refresh(frm) {
		if (frm.doc.reference_doctype !== "GRC Finding") return;
		alphax_grc.ai.add(frm, "Review Closure Evidence", "closure_review", {
			apply: (data, f) => {
				if (data.recommendation) f.set_value("closure_recommendation", data.recommendation);
				if (data.reason) f.set_value("recommendation_reason", data.reason);
				f.set_value("closure_evidence_review", data.evidence_sufficient ? "Sufficient" : "Insufficient");
			},
		});
	},
});
