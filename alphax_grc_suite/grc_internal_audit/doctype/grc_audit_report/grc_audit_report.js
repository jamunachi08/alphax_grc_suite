frappe.ui.form.on("GRC Audit Report", {
	refresh(frm) {
		if (frm.is_new()) return;
		const R = "alphax_grc_suite.internal_audit.reporting.";
		const go = (m, args, msg) => alphax_grc.call(R + m, { report: frm.doc.name, ...(args || {}) }, msg).then(() => frm.reload_doc());
		if (frm.doc.status === "Issued") { frm.disable_form(); frm.set_intro(__("Issued on {0}.", [frm.doc.issued_on]), "green"); }
		if (frm.doc.status === "Draft") {
			frm.add_custom_button(__("Pull Findings"), () => go("pull_findings"), __("Report"));
			frm.add_custom_button(__("Send for Manager Review"), () => go("send_for_review"), __("Report"));
		}
		if (frm.doc.status === "Manager Review") {
			frm.add_custom_button(__("Manager: Reviewed"), () => go("manager_review", { decision: "approve" }), __("Report"));
			frm.add_custom_button(__("Manager: Return"), () => frappe.prompt({ fieldname: "note", fieldtype: "Small Text", label: __("Why"), reqd: 1 },
				(v) => go("manager_review", { decision: "return", note: v.note })), __("Report"));
			if (frm.doc.reviewed_by) frm.add_custom_button(__("CAE: Approve"), () => go("cae_approve", null, __("Approved")), __("Report"));
		}
		if (frm.doc.status === "CAE Approved")
			frm.add_custom_button(__("Issue Report"), () => go("issue", null, __("Issued"))).addClass("btn-primary");
		if (frm.doc.status === "Draft") {
			alphax_grc.ai.add(frm, "Draft Report", "report_draft", {
				ask_lang: 1,
				apply: alphax_grc.ai.set_fields({ executive_summary: "executive_summary_html", background: "background_html",
					objectives_scope: "objectives_scope_html", conclusion: "conclusion_html", overall_rating: "overall_rating" }),
			});
			alphax_grc.ai.add(frm, "Translate Executive Summary (Arabic)", "translate_ar", { apply: alphax_grc.ai.set_fields({ executive_summary_ar: "executive_summary_ar_html" }) });
		}
		alphax_grc.ai.add(frm, "Editorial QA", "editorial_qa", {
			apply: (data, f) => f.set_value("editorial_qa", (data.issues || []).map((i) => `- ${i.location}: ${i.issue} -> ${i.suggestion}`).join("\n")),
		});
		alphax_grc.ai.add(frm, "Thematic Analysis", "theme_analysis");
	},
});
