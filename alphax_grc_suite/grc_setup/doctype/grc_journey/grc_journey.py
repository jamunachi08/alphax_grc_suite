# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, nowdate

COPY = ("step_title", "step_title_ar", "phase", "route_type", "route_target", "guidance", "guidance_ar", "optional")


class GRCJourney(Document):
	def before_insert(self):
		t = frappe.get_doc("GRC Journey Template", self.template)
		if not self.steps:
			for s in t.steps:
				self.append("steps", {k: s.get(k) for k in COPY})
		self.framework = t.framework
		if t.estimated_weeks and not self.target_date:
			self.target_date = add_days(nowdate(), 7 * t.estimated_weeks)

	def after_insert(self):
		if self.framework and not self.assessment and frappe.db.exists("GRC Framework", self.framework):
			a = frappe.get_doc({"doctype": "GRC Assessment", "framework": self.framework, "company": self.company, "client": self.client,
				"title": _("{0} · readiness").format(self.title), "status": "Planned", "lead_assessor": self.journey_owner,
				"end_date": self.target_date, "scope": _("Created by journey {0}").format(self.name)})
			a.insert()
			a.load_requirements(prefill=1)
			self.db_set("assessment", a.name)

	def validate(self):
		for s in self.steps:
			if s.status == "Done" and not s.done_on:
				s.done_by, s.done_on = frappe.session.user, nowdate()
			elif s.status != "Done":
				s.done_by = s.done_on = None
		needed = [s for s in self.steps if not s.optional or s.status in ("Done",)]
		done = [s for s in needed if s.status in ("Done", "Skipped")]
		self.progress = round(len(done) * 100.0 / len(needed), 1) if needed else 0
		if self.progress >= 100 and self.status == "Active":
			self.status = "Completed"
		elif self.progress < 100 and self.status == "Completed":
			self.status = "Active"

	@frappe.whitelist()
	def set_step(self, idx, status, notes=None):
		self.check_permission("write")
		row = next((s for s in self.steps if s.idx == int(idx)), None)
		if not row:
			frappe.throw(_("Step not found."))
		row.status = status
		if notes is not None:
			row.notes = notes
		self.save()
		return self.progress
