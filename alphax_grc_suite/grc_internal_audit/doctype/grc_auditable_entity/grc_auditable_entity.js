frappe.ui.form.on("GRC Auditable Entity", {
	refresh(frm) {
		if (frm.is_new()) return;
		const U = "alphax_grc_suite.internal_audit.universe.";
		frm.add_custom_button(__("Load Risk Factors"), () => alphax_grc.call(U + "load_default_factors", { entity: frm.doc.name }).then(() => frm.reload_doc()), __("Risk"));
		if (frm.doc.residual_rating)
			frm.add_custom_button(__("Approve Rating"), () => alphax_grc.call(U + "approve_rating", { entity: frm.doc.name }, __("Rating approved")).then(() => frm.reload_doc()), __("Risk"));
		if (frm.doc.rerate_required)
			frm.dashboard.set_headline(`<span class="indicator orange">${__("Re-rating required")}: ${frappe.utils.escape_html((frm.doc.rerate_reason || "").split("\n")[0])}</span>`);
		alphax_grc.ai.add(frm, "Suggest Risk Ratings", "entity_risk_rating", {
			apply: (data, f) => {
				(data.factors || []).forEach((s) => {
					let row = (f.doc.risk_factors || []).find((r) => r.risk_factor === s.risk_factor);
					if (!row) row = f.add_child("risk_factors", { risk_factor: s.risk_factor });
					row.ai_suggested_rating = s.rating;
					if (!row.rating || row.rating_source !== "Auditor") {
						row.rating = s.rating;
						row.rating_source = "AI Suggested - Accepted";
					}
					row.confidence = s.confidence;
					row.evidence = s.evidence;
				});
				f.refresh_field("risk_factors");
				frappe.msgprint(__("Suggested ratings applied. Change any rating you disagree with and set its source to 'AI Suggested - Overridden' with a reason."));
			},
		});
		frappe.xcall(U + "get_history", { entity: frm.doc.name }).then((h) => {
			const tbl = (rows, cols) => rows.length ? `<table class="table table-sm table-bordered"><tr>${cols.map((c) => `<th>${c[1]}</th>`).join("")}</tr>` +
				rows.map((r) => `<tr>${cols.map((c) => `<td>${frappe.utils.escape_html(String(r[c[0]] ?? ""))}</td>`).join("")}</tr>`).join("") + "</table>" : `<p class="text-muted">${__("None")}</p>`;
			frm.get_field("history_html").$wrapper.html(
				`<h5>${__("Engagements")}</h5>` + tbl(h.engagements, [["name", "ID"], ["title", __("Title")], ["status", __("Status")], ["opinion", __("Opinion")], ["end_date", __("End")]]) +
				`<h5>${__("Findings")}</h5>` + tbl(h.findings, [["name", "ID"], ["title", __("Title")], ["severity", __("Severity")], ["status", __("Status")], ["theme", __("Theme")]]) +
				`<h5>${__("Monitoring Alerts")}</h5>` + tbl(h.alerts, [["name", "ID"], ["title", __("Title")], ["classification", __("Class")], ["raised_on", __("Raised")]]) +
				`<h5>${__("Self-Assessments")}</h5>` + tbl(h.self_assessments, [["name", "ID"], ["campaign", __("Campaign")], ["score_pct", "%"], ["submitted_on", __("Submitted")]]));
		});
	},
});
