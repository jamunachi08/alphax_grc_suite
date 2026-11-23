frappe.ui.form.on("GRC Business Impact Analysis", {
	refresh(frm) {
		if (frm.doc.criticality) frm.dashboard.add_indicator(__("Criticality: {0}", [__(frm.doc.criticality)]),
			{ Low: "green", Medium: "yellow", High: "orange", Critical: "red" }[frm.doc.criticality]);
		if (frm.doc.gap_count) {
			frm.dashboard.set_headline_alert(__("{0} dependencies cannot recover within this process's RTO/RPO.", [frm.doc.gap_count]), "red");
			if (!frm.is_new()) frm.add_custom_button(__("Raise Gap Findings"), () => frm.call("raise_gap_findings").then((r) =>
				frappe.show_alert(__("{0} findings raised", [r.message]))));
		}
	},
});
