frappe.ui.form.on("GRC Audit Interview", {
	refresh(frm) {
		alphax_grc.ai.add(frm, "Prepare Questions", "interview_questions", {
			ask_lang: 1,
			apply: (data, f) => f.set_value("questions", (data.questions || []).map((q, i) => `${i + 1}. ${q}`).join("\n")),
		});
	},
});
