frappe.ui.form.on("GRC Loss Scenario", {
	refresh(frm) {
		const money = (v) => format_currency(v || 0, frm.doc.currency || "SAR", 0);
		if (frm.doc.ale_mean) {
			frm.dashboard.add_indicator(__("Expected annual loss {0}", [money(frm.doc.ale_mean)]), "orange");
			frm.dashboard.add_indicator(__("P90 {0}", [money(frm.doc.ale_p90)]), "red");
			if (frm.doc.rosi) frm.dashboard.add_indicator(__("ROSI {0}%", [frm.doc.rosi]), frm.doc.rosi > 0 ? "green" : "red");
		}
		const pts = JSON.parse(frm.doc.exceedance_json || "[]");
		const $w = frm.get_field("exceedance_html").$wrapper;
		if (!pts.length) return $w.html(`<p class="text-muted">${__("Save to run the simulation.")}</p>`);
		const W = 560, H = 220, P = 40, maxX = pts[pts.length - 1][0] || 1;
		const x = (v) => P + (v / maxX) * (W - P - 10), y = (p) => H - P + 10 - p * (H - P);
		const line = pts.map((p) => `${x(p[0]).toFixed(1)},${y(p[1]).toFixed(1)}`).join(" ");
		const ticks = [0, 0.25, 0.5, 0.75, 1].map((p) => `<text x="${P - 6}" y="${y(p) + 4}" font-size="10" text-anchor="end">${Math.round(p * 100)}%</text>
			<line x1="${P}" x2="${W - 10}" y1="${y(p)}" y2="${y(p)}" stroke="#eee"/>`).join("");
		const xt = [0, 0.5, 1].map((f) => `<text x="${x(maxX * f)}" y="${H - 8}" font-size="10" text-anchor="middle">${money(maxX * f)}</text>`).join("");
		$w.html(`<svg width="100%" viewBox="0 0 ${W} ${H}">${ticks}${xt}
			<polyline fill="none" stroke="#c0392b" stroke-width="2.5" points="${line}"/></svg>
			<div class="text-muted small">${__("Probability that total annual loss exceeds the amount on the horizontal axis ({0} simulated years).", [frm.doc.iterations])}</div>`);
	},
});
