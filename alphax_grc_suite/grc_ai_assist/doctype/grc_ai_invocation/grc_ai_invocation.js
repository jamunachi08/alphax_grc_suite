
frappe.ui.form.on("GRC AI Invocation", {
	refresh(frm) {
		if (frm.doc.injection_suspected)
			frm.dashboard.add_comment(__("The data sent in this call contained text that tries to instruct the AI: {0}", [frappe.utils.escape_html(frm.doc.injection_notes || "")]), "orange", true);
		if (frm.doc.status !== "Success" || !frm.doc.prompt) return;
		frm.add_custom_button(__("Replay on another provider"), () => {
			frappe.prompt({ fieldtype: "Link", options: "GRC AI Provider", fieldname: "provider", label: __("Provider"), reqd: 1 }, (v) =>
				frappe.call({ method: "alphax_grc_suite.ai.evals.replay", args: { invocation: frm.doc.name, provider: v.provider },
					freeze: true, freeze_message: __("Replaying...") }).then((r) => {
					const m = r.message || {}, e = frappe.utils.escape_html;
					const diff = m.differences ? Object.entries(m.differences).map(([k, d]) => `<tr><td><b>${e(k)}</b></td><td>${e(JSON.stringify(d.original))}</td><td>${e(JSON.stringify(d.replay))}</td></tr>`).join("") : "";
					frappe.msgprint({ title: __("Replay: {0}% similar", [m.similarity]), wide: true, message: (diff
						? `<table class="table table-bordered" style="font-size:12px"><tr><th>${__("Key")}</th><th>${__("Original")}</th><th>${__("Replay")}</th></tr>${diff}</table>`
						: (m.differences ? `<p>${__("Same values.")}</p>` : "")) +
						`<div class="row"><div class="col-sm-6"><h6>${__("Original")}</h6><pre style="white-space:pre-wrap;max-height:300px;overflow:auto">${e(m.original || "")}</pre></div>
						<div class="col-sm-6"><h6>${__("Replay")} (${e(m.provider || "")})</h6><pre style="white-space:pre-wrap;max-height:300px;overflow:auto">${e(m.replay || "")}</pre></div></div>` });
				}), __("Replay on another provider"));
		});
	},
});
