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
	return "".join(html)
