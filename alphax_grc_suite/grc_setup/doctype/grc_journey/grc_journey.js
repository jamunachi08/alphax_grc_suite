// Copyright (c) 2026, Neotec Integrated Solutions
frappe.ui.form.on("GRC Journey", {
	refresh(frm) {
		const $w = frm.fields_dict.steps_html.$wrapper.empty();
		if (frm.is_new()) return;
		if (frm.doc.assessment) frm.add_custom_button(__("Open Assessment"), () => frappe.set_route("Form", "GRC Assessment", frm.doc.assessment));
		const ar = (frappe.boot.lang || "").startsWith("ar"), esc = frappe.utils.escape_html;
		const tone = { "To Do": "gray", "In Progress": "orange", Done: "green", Skipped: "gray" };
		let phase = null;
		const html = (frm.doc.steps || []).map((s) => {
			const head = s.phase && s.phase !== phase ? `<h6 style="margin:14px 0 6px">${esc(__(s.phase))}</h6>` : "";
			phase = s.phase || phase;
			return `${head}<div class="axj" data-idx="${s.idx}" style="display:flex;gap:10px;align-items:flex-start;border:1px solid var(--border-color);border-radius:8px;padding:8px 10px;margin-bottom:6px">
				<span class="indicator-pill ${tone[s.status]}" style="white-space:nowrap">${__(s.status)}</span>
				<div style="flex:1"><b>${s.idx}. ${esc((ar && s.step_title_ar) || s.step_title)}</b>${s.optional ? ` <span class="text-muted small">(${__("optional")})</span>` : ""}
					<div class="text-muted small">${esc((ar && s.guidance_ar) || s.guidance || "")}</div>
					${s.notes ? `<div class="small">${esc(s.notes)}</div>` : ""}</div>
				<div style="white-space:nowrap">${s.route_target ? `<button class="btn btn-xs btn-default axj-go">${__("Open")}</button>` : ""}
					${s.status !== "Done" ? `<button class="btn btn-xs btn-primary axj-done">${__("Done")}</button>` : `<button class="btn btn-xs btn-default axj-undo">${__("Reopen")}</button>`}</div></div>`;
		}).join("");
		$w.html(`<div class="mb-2">${frappe.utils.icon("milestone", "sm")} ${__("Progress")}: <b>${frm.doc.progress || 0}%</b></div>${html}`);
		const step = (el) => frm.doc.steps.find((s) => s.idx === +$(el).closest(".axj").data("idx"));
		$w.find(".axj-go").on("click", function () {
			const s = step(this), t = s.route_target;
			if (s.route_type === "New") frappe.new_doc(t);
			else if (s.route_type === "Page") frappe.set_route(t);
			else if (s.route_type === "Report") frappe.set_route("query-report", t);
			else if (s.route_type === "URL") window.open(t, "_blank");
			else frappe.set_route("List", t);
		});
		const set = (el, status) => frm.call("set_step", { idx: step(el).idx, status }).then(() => frm.reload_doc());
		$w.find(".axj-done").on("click", function () { set(this, "Done"); });
		$w.find(".axj-undo").on("click", function () { set(this, "To Do"); });
	},
});
