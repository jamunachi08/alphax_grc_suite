# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import json

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import escape_html


class GRCManagementReview(Document):
	@frappe.whitelist()
	def pull_inputs(self):
		from alphax_grc_suite.api.cockpit import management_review_inputs

		data = management_review_inputs()
		data["context"] = context_inputs()
		self.inputs_snapshot = json.dumps(data, default=str, indent=1)
		self.save()
		return data

	def onload(self):
		if self.inputs_snapshot:
			self.set_onload("inputs_html", render_inputs(json.loads(self.inputs_snapshot)))


def render_inputs(d):
	k = d.get("kpis", {})
	rows = [
		(_("Open risks"), k.get("open_risks")), (_("High/Critical residual"), k.get("high_risks")),
		(_("Outside appetite"), k.get("outside_appetite")), (_("Open findings"), k.get("open_findings")),
		(_("Overdue actions"), k.get("overdue_actions")), (_("Avg control effectiveness %"), k.get("control_effectiveness")),
		(_("Failing automated checks"), k.get("checks_failing")), (_("Incidents (12m)"), d.get("incidents_12m")),
		(_("Personal-data breaches (12m)"), d.get("breaches_12m")),
	]
	html = ["<table class='table table-bordered table-sm'><tbody>"]
	html += [f"<tr><td>{escape_html(str(a))}</td><td class='text-right'><b>{escape_html(str(b))}</b></td></tr>" for a, b in rows]
	html.append("</tbody></table><h6>" + _("Framework readiness") + "</h6><table class='table table-sm'>")
	html += [f"<tr><td>{escape_html(r.get('title') or r['framework'])}</td><td class='text-right'>{r['score']}%</td></tr>"
		for r in d.get("readiness", [])]
	html.append("</table>")
	c = d.get("context")
	if c:
		html.append("<h6>" + _("Context, interested parties and objectives") + "</h6><table class='table table-sm'>")
		for label, val in ((_("Active context issues (internal / external)"), f"{c.get('internal', 0)} / {c.get('external', 0)}"),
				(_("Interested parties (high relevance)"), f"{c.get('parties', 0)} ({c.get('parties_high', 0)})"),
				(_("Objectives achieved / on track / at risk / overdue"),
					f"{c.get('achieved', 0)} / {c.get('on_track', 0)} / {c.get('at_risk', 0)} / {c.get('overdue', 0)}")):
			html.append(f"<tr><td>{escape_html(str(label))}</td><td class='text-right'><b>{escape_html(val)}</b></td></tr>")
		html.append("</table>")
		for o in c.get("objectives", [])[:15]:
			html.append(f"<div class='small'>• {escape_html(o['objective'])}: {escape_html(_(o['status']))}, {o.get('progress') or 0}%</div>")
	return "".join(html)


def context_inputs():
	"""Clause 9.3 inputs: changes in issues and interested parties, and how objectives are doing."""
	from frappe.utils import nowdate

	out = {"internal": frappe.db.count("GRC Context Issue", {"status": ("!=", "Closed"), "issue_type": "Internal"}),
		"external": frappe.db.count("GRC Context Issue", {"status": ("!=", "Closed"), "issue_type": "External"}),
		"parties": frappe.db.count("GRC Interested Party"),
		"parties_high": frappe.db.count("GRC Interested Party", {"relevance": "High"})}
	objs = frappe.get_all("GRC Security Objective", filters={"status": ("!=", "Cancelled")},
		fields=["objective", "status", "progress", "target_date"], order_by="target_date asc")
	today = nowdate()
	out.update({"achieved": sum(o.status == "Achieved" for o in objs), "on_track": sum(o.status == "On Track" for o in objs),
		"at_risk": sum(o.status == "At Risk" for o in objs),
		"overdue": sum(1 for o in objs if o.status not in ("Achieved", "Not Achieved") and o.target_date and str(o.target_date) < today),
		"objectives": [dict(o) for o in objs]})
	return out
