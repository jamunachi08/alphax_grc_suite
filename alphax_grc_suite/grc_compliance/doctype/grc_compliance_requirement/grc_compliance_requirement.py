# Copyright (c) 2026, Neotec Integrated Solutions
"""Regulatory requirement lifecycle: one requirement is the master record for a regulatory obligation, from receipt
of the circular to certified closure and ongoing monitoring.

Rules enforced on the server:
- the stage moves only through the stage actions, one step at a time, and only when the gate for that step passes
- every move, send-back, sign-off, test sign-off, Not Applicable approval, certification and reopen is written to the
  append-only GRC Compliance Audit Event with the real previous and new values
- Not Applicable needs a rationale and approval by a compliance head who is not the requirement owner
- a sign-off decision can only be recorded by that row's approver; a test can only be signed off by someone other
  than its tester; evidence verified by its own collector does not count
- release is not compliance: closure needs validated obligations, verified evidence and a passed monitoring run,
  certified by a compliance head who is not the owner (maker-checker)
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, cint, date_diff, getdate, now_datetime, nowdate

FLOW = ["Received", "Assessment", "Design", "Delivery", "Validation", "Approval", "Released", "Monitoring", "Closed"]
CLOSED = ("Closed", "Closed - Not Applicable")
HEAD_ROLES = ("GRC Compliance Head", "System Manager")
FREQ_MONTHS = {"Monthly": 1, "Quarterly": 3, "Semi-annual": 6, "Annual": 12}
IMPACT_DIMENSIONS = ["Products and services", "Customers and disclosures", "Channels and payments", "Processes and operations",
	"Core banking and IT systems", "Data, reporting and regulatory returns", "Policies and procedures", "People and training",
	"Third parties and outsourcing", "Risk and controls"]


def log_event(requirement, event, from_stage=None, to_stage=None, details=None):
	frappe.get_doc({"doctype": "GRC Compliance Audit Event", "requirement": requirement, "event": event,
		"from_stage": from_stage, "to_stage": to_stage, "actor": frappe.session.user, "at": now_datetime(),
		"details": (details or "")[:2000]}).insert(ignore_permissions=True)


def is_head(user=None):
	roles = frappe.get_roles(user or frappe.session.user)
	return any(r in roles for r in HEAD_ROLES)


class GRCComplianceRequirement(Document):
	# ── save-time rules ──────────────────────────────────────────────────────
	def before_insert(self):
		self.stage = "Received"
		if not self.impacts:
			for dim in IMPACT_DIMENSIONS:
				self.append("impacts", {"dimension": dim})
		if self.concurrence_template and not self.signoffs:
			self._fill_signoffs()
		if self.regulatory_change and not self.circular_file:
			self.circular_file = frappe.db.get_value("GRC Regulatory Change", self.regulatory_change, "attachment")

	def after_insert(self):
		log_event(self.name, "Created", None, self.stage, self.title)

	def validate(self):
		before = self.get_doc_before_save()
		self._guard_protected(before)
		if self.applicability in ("Partially Applicable", "Not Applicable") and not (self.applicability_rationale or "").strip():
			frappe.throw(_("Give the applicability rationale for {0}.").format(_(self.applicability)))
		if self.compliance_head and self.compliance_head == self.requirement_owner:
			frappe.throw(_("The certifying compliance head cannot be the requirement owner."))
		if self.concurrence_template and not self.signoffs:
			self._fill_signoffs()
		for o in self.obligations:
			if o.control and o.status == "Open":
				o.status = "Mapped"
		self.days_to_due = date_diff(self.due_date, nowdate()) if self.due_date else None
		self.is_overdue = 1 if (self.due_date and self.stage not in CLOSED and getdate(self.due_date) < getdate(nowdate())) else 0

	def _guard_protected(self, before):
		"""Stage, approvals, decisions and sign-offs change only through the actions below."""
		if self.flags.lifecycle_ok or not before:
			return
		for f in ("stage", "na_approved_by", "na_approved_on", "certified_by", "certified_on", "released_on",
				"reopen_count", "reopen_reason", "last_monitoring_result"):
			if (self.get(f) or None) != (before.get(f) or None):
				frappe.throw(_("{0} is changed with the stage actions only.").format(_(self.meta.get_label(f))))
		old = {r.name: r for r in before.signoffs}
		for r in self.signoffs:
			o = old.get(r.name)
			if (r.decision or "Pending") != ((o.decision if o else None) or "Pending") or (o and (r.condition or "") != (o.condition or "")):
				frappe.throw(_("Row {0}: use Record Sign-off; only the approver can record a decision.").format(r.idx))
		old_t = {r.name: r for r in before.tests}
		for r in self.tests:
			o = old_t.get(r.name)
			if cint(r.signed_off) != cint(o.signed_off if o else 0):
				frappe.throw(_("Test row {0}: use Sign Off Test.").format(r.idx))
			if o and cint(o.signed_off) and (r.result != o.result or (r.actual_result or "") != (o.actual_result or "")):
				frappe.throw(_("Test row {0} is signed off and cannot be changed.").format(r.idx))
		if self.stage in CLOSED and before.stage in CLOSED:
			frappe.throw(_("A closed requirement cannot be edited. Reopen it first."))

	def _fill_signoffs(self):
		t = frappe.get_doc("GRC Concurrence Template", self.concurrence_template)
		have = {r.department for r in self.signoffs}
		for row in t.departments:
			if row.department not in have:
				self.append("signoffs", {"department": row.department, "approver": row.approver, "required": row.required, "decision": "Pending"})

	# ── gates ─────────────────────────────────────────────────────────────────
	def next_stage(self):
		if self.stage == "Reopened":
			return "Design"
		if self.stage in CLOSED or self.stage == "Monitoring":
			return None  # Monitoring ends only by certification
		return FLOW[FLOW.index(self.stage) + 1]

	def checks_for(self, target):
		"""List of (passed, message) for moving into `target`."""
		c = []
		if target == "Assessment":
			c.append((bool(self.requirement_owner), _("Requirement owner assigned")))
			c.append((bool(self.due_date), _("Compliance due date set")))
		elif target == "Design":
			c.append((self.applicability in ("Applicable", "Partially Applicable"),
				_("Applicability decided (Not Applicable is closed through approval)")))
			c.append((self.technology_change in ("Yes", "No"), _("Technology change assessed")))
			c.append((any(cint(i.impacted) for i in self.impacts), _("At least one impact dimension marked")))
			c.append((bool(self.applicability_scope), _("Impacted entities, departments, products or channels listed")))
		elif target == "Delivery":
			obl = self.obligations
			c.append((bool(obl), _("Obligations captured")))
			c.append((not [o for o in obl if o.status == "Proposed"], _("No AI-proposed obligation left unconfirmed")))
			c.append((bool(obl) and all(o.control for o in obl), _("Every obligation mapped to a control")))
		elif target == "Validation":
			needs = self.technology_change == "Yes" or cint(self.core_banking_change)
			refs = [r for r in self.change_refs if r.status != "Cancelled"]
			if needs:
				c.append((bool(refs), _("Change references recorded for the technology change")))
			c.append((not [r for r in refs if r.status in ("Open", "In Progress")], _("All changes done")))
			c.append((all(o.status in ("Implemented", "Validated") for o in self.obligations) and bool(self.obligations),
				_("Every obligation implemented")))
		elif target == "Approval":
			t = self.tests
			c.append((bool(t), _("Test cases recorded")))
			c.append((bool(t) and all(x.result == "Passed" for x in t), _("Every test passed (failed tests retested)")))
			c.append((bool(t) and all(cint(x.signed_off) for x in t), _("Every test signed off by someone other than the tester")))
		elif target == "Released":
			req = [s for s in self.signoffs if cint(s.required)]
			c.append((bool(req), _("Required department sign-offs listed")))
			c.append((not [s for s in self.signoffs if s.decision == "Rejected"], _("No department rejected")))
			c.append((bool(req) and all(s.decision in ("Approved", "Approved with Condition") for s in req), _("All required departments concurred")))
		elif target == "Monitoring":
			c.append((bool(self.monitoring_frequency), _("Monitoring frequency set (release alone is not compliance)")))
		elif target == "Closed":
			c += self.closure_checks()
		return c

	def closure_checks(self):
		c = []
		obl = self.obligations
		c.append((bool(obl) and all(o.status == "Validated" for o in obl), _("Every obligation validated")))
		rows = [r for r in self.evidence if r.evidence]
		verified = []
		for r in rows:
			e = frappe.db.get_value("GRC Evidence", r.evidence, ["review_status", "reviewer", "collected_by", "owner"], as_dict=True)
			if e and e.review_status == "Accepted" and e.reviewer and e.reviewer not in (e.collected_by, e.owner):
				verified.append(r.evidence)
		c.append((bool(rows), _("Closure evidence attached")))
		c.append((bool(rows) and len(verified) == len(rows), _("All evidence verified by someone other than its collector ({0} of {1})").format(len(verified), len(rows))))
		since = self.released_on or "1900-01-01"
		passed = frappe.db.count("GRC Compliance Monitoring Run", {"requirement": self.name, "status": "Passed", "performed_on": [">=", since]}) if self.name else 0
		failed_open = frappe.db.count("GRC Compliance Monitoring Run", {"requirement": self.name, "status": ["in", ["Failed", "Overdue"]], "due_on": [">=", since]}) if self.name else 0
		c.append((passed > 0, _("At least one monitoring run passed after release")))
		c.append((failed_open == 0, _("No failed or overdue monitoring run since release")))
		c.append((bool(self.compliance_head), _("Certifying compliance head named")))
		return c

	@frappe.whitelist()
	def gate_status(self):
		target = self.next_stage()
		return {"stage": self.stage, "next": target,
			"checks": [{"ok": ok, "label": label} for ok, label in (self.checks_for(target) if target else [])],
			"closure": [{"ok": ok, "label": label} for ok, label in self.closure_checks()] if self.stage == "Monitoring" else [],
			"can_certify": self.stage == "Monitoring" and is_head() and frappe.session.user != self.requirement_owner}

	# ── stage actions ─────────────────────────────────────────────────────────
	def _move(self, to_stage, event, details=None):
		frm = self.stage
		self.stage = to_stage
		if to_stage == "Released" and not self.released_on:
			self.released_on = nowdate()
		if to_stage == "Monitoring" and not self.next_monitoring_on:
			self.next_monitoring_on = add_months(self.released_on or nowdate(), FREQ_MONTHS.get(self.monitoring_frequency, 3))
		self.flags.lifecycle_ok = True
		self.save()
		self.flags.lifecycle_ok = False
		log_event(self.name, event, frm, to_stage, details)  # previous value captured before the change
		return to_stage

	@frappe.whitelist()
	def advance(self):
		self.check_permission("write")
		target = self.next_stage()
		if not target:
			frappe.throw(_("No further stage from {0}. Monitoring ends with certification.").format(_(self.stage)))
		failed = [label for ok, label in self.checks_for(target) if not ok]
		if failed:
			frappe.throw(_("Cannot move to {0}:").format(_(target)) + "<br>" + "<br>".join("• " + f for f in failed), title=_("Gate not passed"))
		return self._move(target, "Stage Changed")

	@frappe.whitelist()
	def send_back(self, to_stage, reason):
		self.check_permission("write")
		if self.stage in CLOSED:
			frappe.throw(_("Reopen a closed requirement instead."))
		if to_stage not in FLOW or FLOW.index(to_stage) >= FLOW.index(self.stage if self.stage in FLOW else "Design"):
			frappe.throw(_("Send back to an earlier stage."))
		if not (reason or "").strip():
			frappe.throw(_("Give a reason."))
		if FLOW.index(to_stage) < FLOW.index("Released"):
			self.released_on = None
		return self._move(to_stage, "Sent Back", reason)

	@frappe.whitelist()
	def approve_not_applicable(self, note=None):
		if not is_head():
			frappe.throw(_("Only a compliance head can approve Not Applicable."), frappe.PermissionError)
		if frappe.session.user == self.requirement_owner:
			frappe.throw(_("The requirement owner cannot approve their own Not Applicable decision."))
		if self.applicability != "Not Applicable":
			frappe.throw(_("Set applicability to Not Applicable and save first."))
		if not (self.applicability_rationale or "").strip():
			frappe.throw(_("Give the applicability rationale."))
		if self.stage not in ("Received", "Assessment"):
			frappe.throw(_("Not Applicable is decided during assessment."))
		self.na_approved_by = frappe.session.user
		self.na_approved_on = now_datetime()
		self._move("Closed - Not Applicable", "Not Applicable Approved", (note or self.applicability_rationale))
		return self.stage

	@frappe.whitelist()
	def certify_closure(self, statement):
		if self.stage != "Monitoring":
			frappe.throw(_("Closure is certified from Monitoring."))
		if not is_head():
			frappe.throw(_("Only a compliance head can certify closure."), frappe.PermissionError)
		if frappe.session.user == self.requirement_owner:
			frappe.throw(_("The requirement owner cannot certify their own requirement (maker-checker)."))
		if self.compliance_head and frappe.session.user not in (self.compliance_head, "Administrator"):
			frappe.throw(_("Only the named certifying compliance head ({0}) can certify.").format(self.compliance_head))
		if not (statement or "").strip():
			frappe.throw(_("Write the certification statement."))
		failed = [label for ok, label in self.closure_checks() if not ok]
		if failed:
			frappe.throw(_("Cannot close:") + "<br>" + "<br>".join("• " + f for f in failed), title=_("Closure gate not passed"))
		self.certification_statement = statement
		self.certified_by = frappe.session.user
		self.certified_on = now_datetime()
		return self._move("Closed", "Certified", statement)

	@frappe.whitelist()
	def reopen(self, reason):
		if not (is_head() or "GRC Manager" in frappe.get_roles()):
			frappe.throw(_("Only a compliance head or GRC manager can reopen."), frappe.PermissionError)
		if self.stage not in CLOSED + ("Monitoring", "Released"):
			frappe.throw(_("Only released, monitored or closed requirements are reopened."))
		return self._reopen(reason)

	def _reopen(self, reason):
		self.reopen_count = cint(self.reopen_count) + 1
		self.reopen_reason = reason
		self.certified_by = self.certified_on = None
		self.released_on = None
		return self._move("Reopened", "Reopened", reason)

	# ── row actions ───────────────────────────────────────────────────────────
	@frappe.whitelist()
	def apply_concurrence_template(self):
		self.check_permission("write")
		if not self.concurrence_template:
			frappe.throw(_("Choose a concurrence template."))
		self._fill_signoffs()
		self.save()
		return len(self.signoffs)

	@frappe.whitelist()
	def record_signoff(self, row, decision, condition=None):
		r = next((s for s in self.signoffs if s.name == row), None)
		if not r:
			frappe.throw(_("Sign-off row not found."))
		if decision not in ("Approved", "Approved with Condition", "Rejected"):
			frappe.throw(_("Choose a decision."))
		if r.approver != frappe.session.user:
			frappe.throw(_("Only {0} can record the {1} decision.").format(r.approver or _("the named approver"), r.department), frappe.PermissionError)
		if self.stage not in ("Validation", "Approval"):
			frappe.throw(_("Sign-offs are recorded during validation and approval."))
		if decision != "Approved" and not (condition or "").strip():
			frappe.throw(_("Give the condition or reason."))
		r.decision, r.condition, r.decided_on = decision, condition, now_datetime()
		self.flags.lifecycle_ok = True
		self.save()
		self.flags.lifecycle_ok = False
		log_event(self.name, "Sign-off", self.stage, self.stage, f"{r.department}: {decision}. {condition or ''}".strip())
		return decision

	@frappe.whitelist()
	def sign_off_test(self, row):
		r = next((t for t in self.tests if t.name == row), None)
		if not r:
			frappe.throw(_("Test row not found."))
		if r.result != "Passed":
			frappe.throw(_("Only a passed test can be signed off."))
		if not r.tested_by:
			frappe.throw(_("Record who ran the test first."))
		if r.tested_by == frappe.session.user:
			frappe.throw(_("The tester cannot sign off their own test."))
		r.signed_off, r.signed_by, r.signed_on = 1, frappe.session.user, now_datetime()
		self.flags.lifecycle_ok = True
		self.save()
		self.flags.lifecycle_ok = False
		log_event(self.name, "Test Signed Off", self.stage, self.stage, f"Row {r.idx}: {r.test_case[:120]}")
		return True

	@frappe.whitelist()
	def create_monitoring_run(self, due_on=None):
		self.check_permission("write")
		if self.stage not in ("Monitoring", "Released"):
			frappe.throw(_("Monitoring starts after release."))
		run = frappe.get_doc({"doctype": "GRC Compliance Monitoring Run", "requirement": self.name,
			"due_on": due_on or self.next_monitoring_on or nowdate(), "status": "Scheduled",
			"performed_by": None}).insert()
		return run.name


def on_monitoring_result(run, previous_status):
	"""Called by the monitoring run: a pass rolls the schedule on, a failure reopens the requirement."""
	if run.status == previous_status or run.status not in ("Passed", "Failed"):
		return
	req = frappe.get_doc("GRC Compliance Requirement", run.requirement)
	req.flags.lifecycle_ok = True
	req.last_monitoring_result = run.status
	if run.status == "Passed":
		months = FREQ_MONTHS.get(req.monitoring_frequency)
		if months:
			req.next_monitoring_on = add_months(run.due_on or nowdate(), months)
		req.save(ignore_permissions=True)
		log_event(req.name, "Monitoring", req.stage, req.stage, f"{run.name} passed")
	elif req.stage not in ("Received", "Assessment", "Design", "Delivery", "Validation", "Approval", "Reopened", "Closed - Not Applicable"):
		req.flags.ignore_permissions = True
		req._reopen(f"Monitoring run {run.name} failed: {run.result_notes or ''}".strip())


def daily():
	"""Schedule monitoring runs a week ahead, mark overdue runs, flag overdue requirements and submissions."""
	from frappe.utils import add_days

	today = getdate(nowdate())
	for r in frappe.get_all("GRC Compliance Requirement", filters={"stage": "Monitoring", "next_monitoring_on": ["<=", add_days(today, 7)]},
			fields=["name", "next_monitoring_on", "requirement_owner", "title"]):
		if not frappe.db.exists("GRC Compliance Monitoring Run", {"requirement": r.name, "status": "Scheduled"}):
			run = frappe.get_doc({"doctype": "GRC Compliance Monitoring Run", "requirement": r.name, "due_on": r.next_monitoring_on,
				"status": "Scheduled"}).insert(ignore_permissions=True)
			_todo(r.requirement_owner, "GRC Compliance Monitoring Run", run.name, _("Monitoring due for {0}").format(r.title), r.next_monitoring_on)
	for run in frappe.get_all("GRC Compliance Monitoring Run", filters={"status": "Scheduled", "due_on": ["<", today]}, pluck="name"):
		doc = frappe.get_doc("GRC Compliance Monitoring Run", run)
		doc.status = "Overdue"
		doc.save(ignore_permissions=True)
		log_event(doc.requirement, "Monitoring", None, None, f"{doc.name} overdue (due {doc.due_on})")
	for name in frappe.get_all("GRC Compliance Requirement", filters={"stage": ["not in", list(CLOSED)], "due_date": ["is", "set"]}, pluck="name"):
		d = frappe.db.get_value("GRC Compliance Requirement", name, ["due_date", "is_overdue"], as_dict=True)
		flag = 1 if getdate(d.due_date) < today else 0
		frappe.db.set_value("GRC Compliance Requirement", name, {"is_overdue": flag, "days_to_due": date_diff(d.due_date, today)}, update_modified=False)
	for s in frappe.get_all("GRC Regulatory Submission", filters={"status": "Planned"}, fields=["name", "due_date"]):
		frappe.db.set_value("GRC Regulatory Submission", s.name, "is_overdue", 1 if getdate(s.due_date) < today else 0, update_modified=False)


def _todo(user, doctype, name, description, date):
	if not user or frappe.db.exists("ToDo", {"reference_type": doctype, "reference_name": name, "allocated_to": user, "status": "Open"}):
		return
	frappe.get_doc({"doctype": "ToDo", "allocated_to": user, "reference_type": doctype, "reference_name": name,
		"description": description, "date": date}).insert(ignore_permissions=True)
