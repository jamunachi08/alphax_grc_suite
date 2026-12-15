frappe.ui.form.on("GRC Monitoring Alert", {
	refresh(frm) {
		if (frm.is_new()) return;
		const M = "alphax_grc_suite.internal_audit.monitoring.";
		if (!frm.doc.linked_finding && frm.doc.classification !== "False Positive")
			frm.add_custom_button(__("Raise Draft Observation"), () => alphax_grc.call(M + "raise_observation", { alert: frm.doc.name }).then((f) => frappe.set_route("Form", "GRC Finding", f)), __("Decide"));
		frm.add_custom_button(__("Feed Risk Assessment"), () => alphax_grc.call(M + "feed_risk_assessment", { alert: frm.doc.name }, __("Entity flagged for re-rating")).then(() => frm.reload_doc()), __("Decide"));
		alphax_grc.ai.add(frm, "Triage Alert", "alert_triage", {
			apply: (data, f) => {
				if (data.classification) f.set_value("classification", data.classification);
				if (data.related_finding) f.set_value("existing_finding", data.related_finding);
				f.set_value("ai_triage", `${data.reason || ""}\nNext: ${data.next_step || ""}`);
			},
		});
	},
});
