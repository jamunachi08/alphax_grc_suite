# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

from collections import defaultdict

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, flt

from alphax_grc_suite.utils.scoring import sla_due

GAP_SEVERITY = {"Not Implemented": "High", "Partially Implemented": "Medium"}
STATUS_FROM_CONTROLS = {"Operating": "Implemented", "Implemented": "Implemented", "Designed": "Partially Implemented"}


class GRCAssessment(Document):
	def validate(self):
		seen = set()
		for row in self.items:
			if row.requirement in seen:
				frappe.throw(_("Row {0}: requirement {1} appears twice.").format(row.idx, row.requirement))
			seen.add(row.requirement)
			if row.status == "Not Applicable" and not (row.justification or "").strip():
				frappe.throw(_("Row {0} ({1}): a justification is required for Not Applicable.").format(row.idx, row.ref_id))
		self.recalculate()
		if self.status == "Completed" and self.not_assessed:
			frappe.throw(_("{0} requirements are still Not Assessed.").format(self.not_assessed))

	def recalculate(self):
		counts = defaultdict(int)
		maturity = []
		for row in self.items:
			counts[row.status or "Not Assessed"] += 1
			if row.maturity:
				maturity.append(cint(row.maturity.split(" ")[0]))
		self.total_items = len(self.items)
		self.implemented = counts["Implemented"]
		self.partial = counts["Partially Implemented"]
		self.not_implemented = counts["Not Implemented"]
		self.not_applicable = counts["Not Applicable"]
		self.not_assessed = counts["Not Assessed"]
		applicable = self.total_items - self.not_applicable
		self.compliance_pct = round((self.implemented + 0.5 * self.partial) * 100.0 / applicable, 1) if applicable else 0
		self.maturity_avg = round(sum(maturity) / len(maturity), 2) if maturity else 0

	@frappe.whitelist()
	def load_requirements(self, prefill=1):
		"""Add every assessable requirement of the framework that is not yet listed.
		With prefill, status is suggested from mapped AlphaX controls (an assessor still confirms)."""
		existing = {r.requirement for r in self.items}
		reqs = frappe.get_all(
			"GRC Requirement",
			filters={"framework": self.framework, "is_group": 0},
			fields=["name"],
			order_by="sequence asc, ref_id asc",
		)
		ctx = _control_context(self.framework) if cint(prefill) else {}
		added = 0
		for r in reqs:
			if r.name in existing:
				continue
			info = ctx.get(r.name, {})
			self.append("items", {
				"requirement": r.name,
				"status": info.get("status", "Not Assessed"),
				"mapped_controls": info.get("controls"),
				"evidence_count": info.get("evidence", 0),
			})
			added += 1
		self.save()
		return added

	@frappe.whitelist()
	def refresh_context(self):
		ctx = _control_context(self.framework)
		for row in self.items:
			info = ctx.get(row.requirement, {})
			row.mapped_controls = info.get("controls")
			row.evidence_count = info.get("evidence", 0)
		self.save()

	@frappe.whitelist()
	def generate_findings(self):
		created = 0
		for row in self.items:
			if row.status not in GAP_SEVERITY or row.finding:
				continue
			sev = GAP_SEVERITY[row.status]
			finding = frappe.get_doc({
				"doctype": "GRC Finding",
				"title": _("Gap: {0} {1}").format(row.ref_id, row.requirement_title or "")[:140],
				"severity": sev,
				"source_type": "Assessment",
				"source_doctype": self.doctype,
				"source_name": self.name,
				"framework": self.framework,
				"requirement": row.requirement,
				"condition": row.justification or _("Requirement assessed as {0}.").format(row.status),
				"finding_owner": self.lead_assessor,
				"due_date": sla_due(sev),
			}).insert(ignore_permissions=True)
			row.finding = finding.name
			created += 1
		self.save()
		return created


def _control_context(framework):
	rows = frappe.db.sql(
		"""select m.requirement, c.name control, c.status, c.effectiveness_pct
		from `tabGRC Control Mapping` m join `tabGRC Control` c on c.name = m.parent
		where m.framework = %s and m.parenttype = 'GRC Control'""",
		framework,
		as_dict=True,
	)
	evidence = dict(
		frappe.db.sql(
			"""select control, count(*) from `tabGRC Evidence`
			where status in ('Valid','Expiring') and review_status != 'Rejected' and ifnull(control,'')!=''
			group by control"""
		)
	)
	out = {}
	for r in rows:
		info = out.setdefault(r.requirement, {"controls": [], "states": [], "evidence": 0})
		info["controls"].append(r.control)
		info["states"].append(r.status)
		info["evidence"] += cint(evidence.get(r.control))
	for req, info in out.items():
		states = [STATUS_FROM_CONTROLS.get(s) for s in info["states"]]
		if states and all(s == "Implemented" for s in states):
			info["status"] = "Implemented"
		elif any(states):
			info["status"] = "Partially Implemented"
		info["controls"] = ", ".join(info["controls"])
	return out
