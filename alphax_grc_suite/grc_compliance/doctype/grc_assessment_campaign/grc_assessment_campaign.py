# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

TARGET_DOCTYPE = {"Company": "Company", "Auditable Entity": "GRC Auditable Entity", "Client": "GRC Client Profile"}


class GRCAssessmentCampaign(Document):
	def _fill_target_doctypes(self):
		for row in self.targets:
			row.target_doctype = TARGET_DOCTYPE.get(row.target_type)

	def _validate_links(self):
		# Dynamic Links are checked before validate(), so resolve the target DocType first (also for API inserts)
		self._fill_target_doctypes()
		return super()._validate_links()

	def validate(self):
		self._fill_target_doctypes()
		seen = set()
		for row in self.targets:
			key = (row.target_type, row.target)
			if key in seen:
				frappe.throw(_("Row {0}: {1} is listed twice.").format(row.idx, row.target))
			seen.add(key)
		if self.due_date and self.start_date and self.due_date < self.start_date:
			frappe.throw(_("Due date cannot be before the start date."))

	@frappe.whitelist()
	def launch(self):
		"""Create one assessment per target that does not have one yet."""
		self.check_permission("write")
		if not self.targets:
			frappe.throw(_("Add at least one target."))
		made = 0
		for row in self.targets:
			if row.assessment:
				continue
			a = frappe.get_doc({
				"doctype": "GRC Assessment",
				"title": f"{self.title} · {row.target}",
				"framework": self.framework,
				"assessment_type": self.assessment_type,
				"status": "In Progress",
				"start_date": self.start_date,
				"end_date": self.due_date,
				"lead_assessor": row.lead_assessor or self.campaign_owner,
				"company": row.target if row.target_type == "Company" else None,
				"client": row.target if row.target_type == "Client" else None,
				"scope": _("Campaign {0}; target {1}: {2}").format(self.name, _(row.target_type), row.target),
			})
			a.insert()
			a.load_requirements(prefill=1)
			row.assessment = a.name
			made += 1
		self.status = "Launched"
		self.save()
		self.rollup()
		return made

	@frappe.whitelist()
	def rollup(self):
		names = [r.assessment for r in self.targets if r.assessment]
		data = {a.name: a for a in frappe.get_all("GRC Assessment", filters={"name": ("in", names)},
			fields=["name", "status", "compliance_pct", "total_items", "not_assessed", "not_applicable"])} if names else {}
		comp, assessed, low = [], [], None
		for row in self.targets:
			a = data.get(row.assessment)
			if not a:
				continue
			row.status = a.status
			row.compliance_pct = a.compliance_pct
			row.assessed_pct = round((a.total_items - a.not_assessed) * 100.0 / a.total_items, 1) if a.total_items else 0
			comp.append(row.compliance_pct or 0)
			assessed.append(row.assessed_pct)
			if low is None or (row.compliance_pct or 0) < (low.compliance_pct or 0):
				low = row
		self.avg_compliance = round(sum(comp) / len(comp), 1) if comp else 0
		self.avg_assessed = round(sum(assessed) / len(assessed), 1) if assessed else 0
		self.lowest_target = f"{low.target} ({low.compliance_pct or 0}%)" if low else None
		self.last_rollup_on = now_datetime()
		if self.status == "Launched" and data and all(a.status == "Completed" for a in data.values()):
			self.status = "Closed"
		self.flags.ignore_validate_update_after_submit = True
		self.save(ignore_permissions=True)
		return {"avg_compliance": self.avg_compliance, "avg_assessed": self.avg_assessed}

	@frappe.whitelist()
	def domain_comparison(self):
		"""Compliance % per framework domain (top-level requirement group) per target, for the comparison chart."""
		names = {r.assessment: r.target for r in self.targets if r.assessment}
		if not names:
			return {"domains": [], "series": []}
		reqs = {r.name: r for r in frappe.get_all("GRC Requirement", filters={"framework": self.framework},
			fields=["name", "parent_requirement", "is_group", "title", "ref_id"])}

		def top(name):
			seen = 0
			while reqs.get(name) and reqs[name].parent_requirement and seen < 10:
				name = reqs[name].parent_requirement
				seen += 1
			return name

		items = frappe.get_all("GRC Assessment Item", filters={"parent": ("in", list(names)), "parenttype": "GRC Assessment"},
			fields=["parent", "requirement", "status"])
		agg = {}
		for it in items:
			if it.status in ("Not Applicable",):
				continue
			d = top(it.requirement)
			cell = agg.setdefault((it.parent, d), [0, 0])
			cell[1] += 1
			cell[0] += 1 if it.status == "Implemented" else 0.5 if it.status == "Partially Implemented" else 0
		domains = sorted({d for _p, d in agg}, key=lambda d: (reqs.get(d).ref_id if reqs.get(d) else d) or "")
		label = lambda d: (f"{reqs[d].ref_id} {reqs[d].title}" if reqs.get(d) else d)[:40]
		series = [{"name": names[p], "values": [round(agg[(p, d)][0] * 100.0 / agg[(p, d)][1], 1) if (p, d) in agg else 0 for d in domains]}
			for p in names]
		return {"domains": [label(d) for d in domains], "series": series}
