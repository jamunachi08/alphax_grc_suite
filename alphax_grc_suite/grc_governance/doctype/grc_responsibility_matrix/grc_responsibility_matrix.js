// Copyright (c) 2026, Neotec Integrated Solutions
frappe.ui.form.on("GRC Responsibility Matrix", {
	refresh(frm) {
		const $w = frm.fields_dict.matrix_html.$wrapper.empty();
		if (frm.is_new() || !frm.doc.activities || !frm.doc.activities.length) return;
		frm.call("grid").then((r) => {
			const g = r.message, esc = frappe.utils.escape_html, ar = (frappe.boot.lang || "").startsWith("ar");
			const col = { R: "#1d4f86", A: "#c0392b", C: "#9a6b00", I: "#5c6b7a" };
			const cell = (v) => v ? v.split("").map((l) => `<b style="color:${col[l]}">${l}</b>`).join("") : "";
			$w.html(`<div style="overflow-x:auto"><table class="table table-bordered table-sm" style="font-size:12px">
				<thead><tr><th>${__("Activity")}</th>${g.actors.map((a) => `<th style="text-align:center">${esc(a)}</th>`).join("")}</tr></thead>
				<tbody>${g.rows.map((x) => `<tr><td>${esc((ar && x.activity_ar) || x.activity)}</td>${x.cells.map((c) => `<td style="text-align:center">${cell(c)}</td>`).join("")}</tr>`).join("")}</tbody>
				<tfoot><tr><td class="text-muted">${__("R/A load")}</td>${g.actors.map((a) => `<td style="text-align:center" class="text-muted">${g.load[a]}</td>`).join("")}</tr></tfoot>
				</table></div><div class="text-muted small">R = ${__("Responsible")} · A = ${__("Accountable")} · C = ${__("Consulted")} · I = ${__("Informed")}</div>`);
		});
		if (frm.doc.status === "Draft" && frappe.user.has_role(["GRC Manager", "System Manager"]))
			frm.add_custom_button(__("Approve"), () => { frm.set_value("status", "Approved"); frm.save(); });
	},
});
