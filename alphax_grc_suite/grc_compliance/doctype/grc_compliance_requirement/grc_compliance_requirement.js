// AlphaX GRC: regulatory requirement lifecycle (stage gates, sign-offs, certification)
const RCM_FLOW = ["Received", "Assessment", "Design", "Delivery", "Validation", "Approval", "Released", "Monitoring", "Closed"];

frappe.ui.form.on("GRC Compliance Requirement", {
	refresh(frm) {
		frm.set_query("approver", "signoffs", () => ({ filters: { enabled: 1 } }));
		rcm.indicator(frm);
		if (frm.is_new()) return;
		rcm.gate(frm);
		const st = frm.doc.stage;
		const closed = st === "Closed" || st === "Closed - Not Applicable";
		if (!closed && st !== "Monitoring")
			frm.add_custom_button(__("Move to Next Stage"), () =>
				rcm.act(frm, "advance")).addClass("btn-primary");
		if (!closed && RCM_FLOW.indexOf(st) > 0)
			frm.add_custom_button(__("Send Back"), () => rcm.send_back(frm), __("Stage"));
		if (["Received", "Assessment"].includes(st) && frm.doc.applicability === "Not Applicable")
			frm.add_custom_button(__("Approve Not Applicable"), () =>
				frappe.prompt([{ fieldname: "note", fieldtype: "Small Text", label: __("Approval note") }],
					(v) => rcm.act(frm, "approve_not_applicable", { note: v.note }), __("Approve Not Applicable")), __("Stage"));
		if (st === "Monitoring") {
			frm.add_custom_button(__("Certify Closure"), () =>
				frappe.prompt([{ fieldname: "statement", fieldtype: "Small Text", reqd: 1, label: __("Certification statement"),
					default: __("I certify that the obligations of this requirement are implemented, tested, evidenced and operating.") }],
					(v) => rcm.act(frm, "certify_closure", { statement: v.statement }), __("Certify Closure")), __("Stage"));
			frm.add_custom_button(__("New Monitoring Run"), () =>
				rcm.act(frm, "create_monitoring_run", {}, false).then((r) => frappe.set_route("Form", "GRC Compliance Monitoring Run", r.message)), __("Monitoring"));
		}
		if (["Released", "Monitoring", "Closed", "Closed - Not Applicable"].includes(st))
			frm.add_custom_button(__("Reopen"), () =>
				frappe.prompt([{ fieldname: "reason", fieldtype: "Small Text", reqd: 1, label: __("Reason") }],
					(v) => rcm.act(frm, "reopen", { reason: v.reason }), __("Reopen")), __("Stage"));
		if (["Validation", "Approval"].includes(st) && (frm.doc.signoffs || []).some((s) => s.approver === frappe.session.user && s.decision === "Pending"))
			frm.add_custom_button(__("Record My Sign-off"), () => rcm.signoff(frm), __("Actions"));
		if ((frm.doc.tests || []).some((t) => t.result === "Passed" && !t.signed_off && t.tested_by !== frappe.session.user))
			frm.add_custom_button(__("Sign Off Tests"), () => rcm.sign_tests(frm), __("Actions"));
		if (frm.doc.concurrence_template && !closed)
			frm.add_custom_button(__("Apply Concurrence Template"), () =>
				rcm.act(frm, "apply_concurrence_template"), __("Actions"));
		frm.add_custom_button(__("Regulatory Submission"), () =>
			frappe.new_doc("GRC Regulatory Submission", { regulator: frm.doc.regulator, requirement: frm.doc.name, title: frm.doc.title }), __("Create"));
		frm.add_custom_button(__("Audit Trail"), () =>
			frappe.set_route("List", "GRC Compliance Audit Event", { requirement: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Clause to Evidence Traceability"), () =>
			frappe.set_route("query-report", "GRC Clause Traceability", { requirement: frm.doc.name }), __("View"));
		if (alphax_grc && alphax_grc.ai && !closed)
			alphax_grc.ai.add(frm, "Propose Obligations from Circular", "circular_obligations", {
				ask_lang: true,
				apply: (data, f) => {
					(data.obligations || []).forEach((o) => f.add_child("obligations", {
						clause_ref: o.clause_ref, obligation: o.obligation, obligation_ar: o.obligation_ar,
						control: o.control || null, control_type: o.control_type || "", department: o.department, status: "Proposed",
					}));
					f.refresh_field("obligations");
					(data.impacted_dimensions || []).forEach((dim) => {
						const row = (f.doc.impacts || []).find((i) => (i.dimension || "").toLowerCase() === String(dim).toLowerCase());
						if (row) frappe.model.set_value(row.doctype, row.name, "impacted", 1);
					});
					if (data.summary && !f.doc.summary) f.set_value("summary", data.summary);
					frappe.msgprint(__("Proposed obligations were added with status Proposed. Review each one and set it to Open to confirm. AI output is a suggestion, not legal advice."));
				},
			});
	},
	concurrence_template(frm) {
		if (frm.is_new() && frm.doc.concurrence_template)
			frappe.db.get_doc("GRC Concurrence Template", frm.doc.concurrence_template).then((t) => {
				const have = (frm.doc.signoffs || []).map((s) => s.department);
				(t.departments || []).filter((d) => !have.includes(d.department)).forEach((d) =>
					frm.add_child("signoffs", { department: d.department, approver: d.approver, required: d.required, decision: "Pending" }));
				frm.refresh_field("signoffs");
			});
	},
	regulatory_change(frm) {
		if (!frm.doc.regulatory_change) return;
		frappe.db.get_value("GRC Regulatory Change", frm.doc.regulatory_change, ["title", "title_ar", "effective_on", "published_on", "attachment"]).then(({ message: m }) => {
			if (!m) return;
			if (!frm.doc.title) frm.set_value("title", m.title);
			if (!frm.doc.title_ar && m.title_ar) frm.set_value("title_ar", m.title_ar);
			if (!frm.doc.effective_date && m.effective_on) frm.set_value("effective_date", m.effective_on);
			if (!frm.doc.issue_date && m.published_on) frm.set_value("issue_date", m.published_on);
			if (!frm.doc.circular_file && m.attachment) frm.set_value("circular_file", m.attachment);
		});
	},
});

const rcm = {
	act(frm, method, args = {}, reload = true) {
		const go = () => frappe.call({ method: "alphax_grc_suite.api.rcm.action", args: { name: frm.doc.name, method, args }, freeze: true })
			.then((r) => { if (reload) frm.reload_doc(); return r; });
		return frm.is_dirty() ? frm.save().then(go) : go();
	},
	indicator(frm) {
		const colour = { Closed: "green", "Closed - Not Applicable": "gray", Reopened: "red", Monitoring: "blue", Released: "blue" }[frm.doc.stage] || "orange";
		if (!frm.is_new()) frm.page.set_indicator(__(frm.doc.stage), frm.doc.is_overdue ? "red" : colour);
	},
	gate(frm) {
		const wrap = frm.get_field("gate_html").$wrapper;
		const steps = RCM_FLOW.map((s) => {
			const i = RCM_FLOW.indexOf(frm.doc.stage), j = RCM_FLOW.indexOf(s);
			const cls = s === frm.doc.stage ? "background:var(--primary);color:#fff" : j < i ? "background:var(--green-100);color:var(--green-700)" : "background:var(--gray-100);color:var(--text-muted)";
			return `<span style="padding:3px 9px;border-radius:12px;font-size:11px;white-space:nowrap;${cls}">${__(s)}</span>`;
		}).join('<span style="color:var(--text-muted)">›</span>');
		wrap.html(`<div style="display:flex;flex-wrap:wrap;gap:4px;align-items:center;margin-bottom:10px">${steps}</div><div class="rcm-checks text-muted small">${__("Checking...")}</div>`);
		frm.call("gate_status").then((r) => {
			const g = r.message || {};
			const li = (c) => `<div>${c.ok ? '<span style="color:var(--green-600)">✓</span>' : '<span style="color:var(--red-500)">✗</span>'} ${frappe.utils.escape_html(c.label)}</div>`;
			let html = "";
			if (g.next) html += `<b>${__("To move to {0}", [__(g.next)])}</b>${(g.checks || []).map(li).join("")}`;
			if ((g.closure || []).length) html += `<b>${__("To certify closure")}</b>${g.closure.map(li).join("")}`;
			if (!html) html = __("No further stage.");
			wrap.find(".rcm-checks").removeClass("text-muted").html(html);
		});
	},
	send_back(frm) {
		const i = RCM_FLOW.indexOf(frm.doc.stage);
		frappe.prompt([
			{ fieldname: "to_stage", fieldtype: "Select", reqd: 1, label: __("Send back to"), options: RCM_FLOW.slice(0, Math.max(i, 1)).join("\n") },
			{ fieldname: "reason", fieldtype: "Small Text", reqd: 1, label: __("Reason") },
		], (v) => rcm.act(frm, "send_back", v), __("Send Back"));
	},
	signoff(frm) {
		const mine = (frm.doc.signoffs || []).filter((s) => s.approver === frappe.session.user && s.decision === "Pending");
		frappe.prompt([
			{ fieldname: "row", fieldtype: "Select", reqd: 1, label: __("Department"), options: mine.map((s) => ({ value: s.name, label: s.department })), default: mine[0].name },
			{ fieldname: "decision", fieldtype: "Select", reqd: 1, label: __("Decision"), options: "Approved\nApproved with Condition\nRejected" },
			{ fieldname: "condition", fieldtype: "Small Text", label: __("Condition or reason"), depends_on: "eval:doc.decision!='Approved'" },
		], (v) => rcm.act(frm, "record_signoff", v), __("Record Sign-off"));
	},
	sign_tests(frm) {
		const rows = (frm.doc.tests || []).filter((t) => t.result === "Passed" && !t.signed_off && t.tested_by !== frappe.session.user);
		frappe.confirm(__("Sign off {0} passed test(s)?", [rows.length]), () =>
			rows.reduce((p, t) => p.then(() => rcm.act(frm, "sign_off_test", { row: t.name }, false)), Promise.resolve()).then(() => frm.reload_doc()));
	},
};
