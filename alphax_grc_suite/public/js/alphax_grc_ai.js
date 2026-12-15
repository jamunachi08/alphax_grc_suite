// AlphaX GRC: shared helpers for AI drafts with an auditor checkpoint.
frappe.provide("alphax_grc");

alphax_grc.call = function (method, args, done_msg) {
	return frappe.call({ method, args, freeze: true }).then((r) => {
		if (done_msg) frappe.show_alert({ message: done_msg, indicator: "green" });
		return r.message;
	});
};

alphax_grc.ai = {
	_enabled: null,
	enabled() {
		if (this._enabled !== null) return Promise.resolve(this._enabled);
		return frappe.xcall("alphax_grc_suite.internal_audit.ai_api.enabled").then((v) => (this._enabled = !!v));
	},
	add(frm, label, skill, opts = {}) {
		this.enabled().then((on) => {
			if (!on || frm.is_new()) return;
			frm.add_custom_button(__(label), () => this.run(frm, skill, opts), __("AI Assist"));
		});
	},
	run(frm, skill, opts = {}) {
		const go = (lang) =>
			frappe.call({
				method: "alphax_grc_suite.internal_audit.ai_api.run",
				args: { skill, doctype: frm.doctype, name: frm.docname, lang, extra: opts.extra || null },
				freeze: true,
				freeze_message: __("Asking the AI assistant..."),
			}).then((r) => this.show(frm, r.message, opts));
		if (opts.ask_lang) {
			frappe.prompt([{ fieldname: "lang", fieldtype: "Select", label: __("Language"), options: "en\nar", default: "en" }],
				(v) => go(v.lang), __("Output language"));
		} else go(opts.lang || "en");
	},
	_render(data) {
		if (data === null || data === undefined) return "";
		if (typeof data !== "object") return frappe.utils.escape_html(String(data));
		if (Array.isArray(data))
			return "<ul>" + data.map((d) => "<li>" + this._render(d) + "</li>").join("") + "</ul>";
		return Object.keys(data)
			.map((k) => {
				const v = data[k];
				const html = typeof v === "string" && /_html$/.test(k) ? v : this._render(v);
				return `<div style="margin-bottom:8px"><b>${frappe.utils.escape_html(frappe.model.unscrub(k.replace(/_html$/, "")))}</b><div>${html}</div></div>`;
			})
			.join("");
	},
	show(frm, res, opts) {
		const data = res.data || res.text;
		const d = new frappe.ui.Dialog({
			title: __("AI draft - review before use"),
			size: "large",
			fields: [
				{ fieldtype: "HTML", fieldname: "note", options: `<div class="text-muted small" style="margin-bottom:8px">${__("Draft from {0}. Nothing has been saved. Apply copies it into the form for you to edit; your decision is logged.", [res.invocation])}</div>` },
				{ fieldtype: "HTML", fieldname: "body", options: `<div style="max-height:60vh;overflow:auto">${this._render(data)}</div>` },
				{ fieldtype: "Small Text", fieldname: "note_text", label: __("Reviewer note (optional)") },
			],
			primary_action_label: opts.apply ? __("Apply") : __("Accept"),
			primary_action: (v) => {
				Promise.resolve(opts.apply ? opts.apply(res.data || {}, frm, res) : null).then((edited) => {
					frappe.xcall("alphax_grc_suite.internal_audit.ai_api.review", {
						invocation: res.invocation, status: edited === "edited" ? "Edited and Accepted" : "Accepted", note: v.note_text,
					});
					d.hide();
				});
			},
			secondary_action_label: __("Reject"),
			secondary_action: () => {
				frappe.xcall("alphax_grc_suite.internal_audit.ai_api.review", {
					invocation: res.invocation, status: "Rejected", note: d.get_value("note_text"),
				});
				d.hide();
			},
		});
		d.show();
	},
	set_fields(map) {
		// map: { form_fieldname: output_key }
		return (data, frm) => {
			Object.entries(map).forEach(([field, key]) => {
				if (data[key] !== undefined && data[key] !== null && data[key] !== "") frm.set_value(field, data[key]);
			});
			frappe.show_alert({ message: __("Draft applied. Review and save."), indicator: "blue" });
		};
	},
};
