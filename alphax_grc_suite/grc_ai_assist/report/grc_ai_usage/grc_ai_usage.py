# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe import _
from frappe.utils import add_days, flt, getdate


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {"creation": ("between", (f.from_date or add_days(getdate(), -90), add_days(f.to_date or getdate(), 1)))}
	if f.provider:
		cond["provider"] = f.provider
	group = {"Skill": "skill", "Provider": "provider", "User": "user", "Review Status": "review_status"}.get(f.group_by or "Skill", "skill")
	rows = frappe.get_list("GRC AI Invocation", filters=cond, fields=[group + " as grp", "status", "review_status", "input_tokens",
		"output_tokens", "duration_ms", "cost_estimate"], limit_page_length=0)
	by = {}
	for r in rows:
		g = by.setdefault(r.grp or _("(not set)"), frappe._dict(group=r.grp or _("(not set)"), calls=0, failed=0, accepted=0, edited=0,
			rejected=0, draft=0, tokens=0, cost=0.0, ms=0))
		g.calls += 1
		g.failed += 1 if r.status == "Failed" else 0
		g.accepted += 1 if r.review_status == "Accepted" else 0
		g.edited += 1 if r.review_status == "Edited and Accepted" else 0
		g.rejected += 1 if r.review_status == "Rejected" else 0
		g.draft += 1 if r.review_status == "Draft" and r.status == "Success" else 0
		g.tokens += (r.input_tokens or 0) + (r.output_tokens or 0)
		g.cost += flt(r.cost_estimate)
		g.ms += r.duration_ms or 0
	data = []
	for g in sorted(by.values(), key=lambda x: -x.calls):
		decided = g.accepted + g.edited + g.rejected
		g.acceptance = round((g.accepted + g.edited) * 100.0 / decided, 1) if decided else None
		g.avg_seconds = round(g.ms / g.calls / 1000.0, 1) if g.calls else 0
		g.cost = round(g.cost, 4)
		g.pop("ms")
		data.append(g)
	cols = [
		{"fieldname": "group", "label": _(f.group_by or "Skill"), "fieldtype": "Data", "width": 190},
		{"fieldname": "calls", "label": _("Calls"), "fieldtype": "Int", "width": 70},
		{"fieldname": "failed", "label": _("Failed"), "fieldtype": "Int", "width": 70},
		{"fieldname": "draft", "label": _("Awaiting Review"), "fieldtype": "Int", "width": 120},
		{"fieldname": "accepted", "label": _("Accepted"), "fieldtype": "Int", "width": 90},
		{"fieldname": "edited", "label": _("Edited and Accepted"), "fieldtype": "Int", "width": 140},
		{"fieldname": "rejected", "label": _("Rejected"), "fieldtype": "Int", "width": 80},
		{"fieldname": "acceptance", "label": _("Acceptance %"), "fieldtype": "Percent", "width": 110},
		{"fieldname": "tokens", "label": _("Tokens"), "fieldtype": "Int", "width": 100},
		{"fieldname": "avg_seconds", "label": _("Avg Seconds"), "fieldtype": "Float", "width": 100},
		{"fieldname": "cost", "label": _("Cost Estimate (USD)"), "fieldtype": "Float", "width": 130},
	]
	chart = {"data": {"labels": [d.group for d in data[:12]], "datasets": [{"name": _("Accepted"), "values": [d.accepted + d.edited for d in data[:12]]},
		{"name": _("Rejected"), "values": [d.rejected for d in data[:12]]}, {"name": _("Awaiting Review"), "values": [d.draft for d in data[:12]]}]},
		"type": "bar", "barOptions": {"stacked": 1}}
	total = sum(d.calls for d in data)
	summary = [{"label": _("Calls"), "value": total, "indicator": "blue"},
		{"label": _("Awaiting Review"), "value": sum(d.draft for d in data), "indicator": "orange"},
		{"label": _("Cost Estimate (USD)"), "value": round(sum(d.cost for d in data), 2), "indicator": "blue"}]
	return cols, data, None, chart, summary
