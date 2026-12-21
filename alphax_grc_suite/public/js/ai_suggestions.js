// AI automations: show pending AI suggestions on any form and let a person accept fields, create proposed items, or reject with a reason.
frappe.provide("axg");
axg.ai_auto = {
	M: "alphax_grc_suite.ai.automation.",
	esc: (s) => frappe.utils.escape_html(s == null ? "" : String(s)),
	ar: () => (frappe.boot.lang || "").startsWith("ar"),

	review(name, after) {
		frappe.xcall(this.M + "suggestion_view", { name }).then((v) => this.dialog(v, after));
	},

	dialog(v, after) {
		const e = this.esc, ar = this.ar();
		const title = (ar && v.automation_title_ar) || v.automation_title || __("AI suggestion");
		const conf = v.confidence == null ? "" : `<span class="axd-pill ${v.confidence >= 80 ? "green" : v.confidence >= 60 ? "orange" : "red"}">${__("Confidence {0}%", [Math.round(v.confidence)])}</span>`;
		const fields = (v.fields || []).map((f, i) => `<tr>
			<td style="width:28px"><input type="checkbox" class="axai-f" data-f="${e(f.fieldname)}" ${f.applied ? "checked disabled" : "checked"}></td>
			<td><b>${e(__(f.label || f.fieldname))}</b>${f.applied ? ` <span class="axd-pill blue">${__("Applied")}</span>` : ""}</td>
			<td class="text-muted" style="white-space:pre-wrap">${e(f.current) || "<i>" + __("empty") + "</i>"}</td>
			<td style="white-space:pre-wrap">${e(f.suggested)}</td></tr>`).join("");
		const items = (v.items || []).map((it, i) => {
			const o = typeof it === "object" ? it : { title: String(it) };
			return `<div style="padding:6px 0;border-top:1px solid var(--border-color)"><label style="display:flex;gap:8px;align-items:flex-start;font-weight:normal">
				<input type="checkbox" class="axai-i" data-i="${i}" checked><span><b>${e(o.title)}</b>${o.priority ? ` · ${e(__(o.priority))}` : ""}${o.due_in_days ? ` · ${__("{0} days", [o.due_in_days])}` : ""}
				<div class="text-muted">${e(o.description || "")}</div></span></label></div>`;
		}).join("");
		const d = new frappe.ui.Dialog({
			title: title, size: "large",
			fields: [{ fieldtype: "HTML", fieldname: "body" }, { fieldtype: "Small Text", fieldname: "reason", label: __("Reason (needed if you reject everything)") }],
			primary_action_label: (v.fields || []).length || (v.items || []).length ? __("Accept selected") : __("Mark as useful"),
			primary_action: () => this.submit(v, d, false, after),
			secondary_action_label: __("Reject"),
			secondary_action: () => this.submit(v, d, true, after),
		});
		d.fields_dict.body.$wrapper.html(`<div class="axai">
			${v.urgent ? `<div class="alert alert-danger" style="margin-bottom:8px">${__("Marked urgent by the automation.")}</div>` : ""}
			${v.injection_suspected ? `<div class="alert alert-warning" style="margin-bottom:8px"><b>${__("The record contains text that tries to instruct the AI.")}</b> ${__("Nothing was applied automatically. Check each value against the record.")}<div class="text-muted">${e(v.injection_notes || "")}</div></div>` : ""}
			<div style="display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin-bottom:6px">${conf}
				${v.reference_name ? `<a href="/app/${frappe.router.slug(v.reference_doctype)}/${encodeURIComponent(v.reference_name)}">${e(__(v.reference_doctype))} ${e(v.reference_name)}</a>` : ""}
				<span class="text-muted">${e(v.name)}</span></div>
			${v.summary ? `<p style="font-size:14px">${e(v.summary)}</p>` : ""}
			${v.rationale ? `<p class="text-muted"><b>${__("Why")}:</b> ${e(v.rationale)}</p>` : ""}
			${fields ? `<h5>${__("Fields")}</h5><table class="table table-bordered" style="font-size:12px"><thead><tr><th></th><th>${__("Field")}</th><th>${__("Now")}</th><th>${__("Suggested")}</th></tr></thead><tbody>${fields}</tbody></table>` : ""}
			${items ? `<h5>${__("Proposed items")}</h5>${items}` : ""}
			${v.advice ? `<h5>${__("Advice")}</h5><div class="ql-editor read-mode" style="padding:0">${frappe.utils.xss_sanitise ? frappe.utils.xss_sanitise(v.advice) : e(v.advice)}</div>` : ""}
			<p class="text-muted" style="margin-top:10px;font-size:11px">${__("Written by AI. Check it before you accept. Your decision teaches the automation.")}</p></div>`);
		if (v.status === "Applied Automatically") {
			d.set_secondary_action_label(__("Undo"));
			d.set_secondary_action(() => {
				frappe.prompt({ fieldtype: "Small Text", fieldname: "reason", label: __("Why undo?"), reqd: 1 }, (x) =>
					frappe.xcall(this.M + "undo", { suggestion: v.name, reason: x.reason }).then(() => { d.hide(); frappe.show_alert(__("Undone")); after && after(); }));
			});
		}
		d.show();
	},

	submit(v, d, reject, after) {
		const $b = d.fields_dict.body.$wrapper;
		const accept = reject ? [] : $b.find(".axai-f:checked:not(:disabled)").map((i, el) => $(el).data("f")).get();
		const items = reject ? [] : $b.find(".axai-i:checked").map((i, el) => $(el).data("i")).get();
		const reason = d.get_value("reason");
		const nothing = !accept.length && !items.length && !(v.fields || []).some((f) => f.applied);
		if ((reject || nothing) && (v.fields || []).length + (v.items || []).length && !reason) {
			frappe.msgprint(__("Give a reason for rejecting, so the automation can learn from it."));
			return;
		}
		frappe.xcall(this.M + "decide", { suggestion: v.name, accept, items, reason }).then((r) => {
			d.hide();
			frappe.show_alert({ message: __("Suggestion {0}", [__(r.status)]) + (r.created && r.created.length ? " · " + __("{0} created", [r.created.join(", ")]) : ""), indicator: r.status === "Rejected" ? "orange" : "green" });
			after && after();
		});
	},
};

$(document).on("form-refresh", (e, frm) => {
	if (!frm || frm.is_new() || !(frappe.boot.grc_ai_auto_doctypes || []).includes(frm.doctype)) return;
	frappe.xcall(axg.ai_auto.M + "pending_for", { doctype: frm.doctype, name: frm.doc.name }).then((list) => {
		if (!list || !list.length || frm.doc.name !== list[0].reference_name) return;
		const s = list[0], urgent = list.some((x) => x.urgent);
		const label = s.status === "Applied Automatically" ? __("AI filled some fields. Review or undo") : __("AI suggestion ready ({0})", [list.length]);
		frm.dashboard.set_headline_alert(`<div class="row"><div class="col-xs-12"><span class="indicator ${urgent ? "red" : "blue"}">${axg.ai_auto.esc(label)}${s.summary ? ": " + axg.ai_auto.esc(s.summary).slice(0, 160) : ""}</span></div></div>`);
		frm.add_custom_button(label, () => axg.ai_auto.review(s.name, () => frm.reload_doc()), __("AI"));
	}).catch(() => {});
});
