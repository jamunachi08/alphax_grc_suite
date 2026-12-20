# Copyright (c) 2026, Neotec Integrated Solutions
"""Board and committee meetings: agenda, board pack with a live GRC dashboard, attendance and quorum, minutes
approved by the chair or secretary, and action items tracked as GRC actions."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, cint, escape_html, now_datetime, nowdate

from alphax_grc_suite.grc_governance.doctype.grc_board.grc_board import current_members

STAFF = {"System Manager", "GRC Manager", "GRC Board Secretary"}


class GRCBoardMeeting(Document):
	def validate(self):
		before = self.get_doc_before_save()
		if before and before.status != self.status and not self.flags.status_ok:
			frappe.throw(_("Use the meeting actions to change the status."))
		if before and before.status == "Minutes Approved" and not self.flags.status_ok:
			frappe.throw(_("Approved minutes are locked."))
		if not self.attendance:
			for m in current_members(self.board):
				self.append("attendance", {"user": m.user, "full_name": m.full_name, "role": m.role, "voting": m.voting})
		voting = [a for a in self.attendance if cint(a.voting)]
		present = [a for a in voting if cint(a.attended) or cint(a.by_proxy)]
		quorum = frappe.db.get_value("GRC Board", self.board, "quorum_percent") or 50
		self.quorum_met = 1 if voting and len(present) * 100 >= quorum * len(voting) else 0
		self.attendance_summary = _("{0} of {1} voting members present").format(len(present), len(voting))

	def _staff(self):
		if not STAFF & set(frappe.get_roles()):
			frappe.throw(_("Only the board secretary or a GRC Manager can do this."), frappe.PermissionError)

	def _set_status(self, status):
		self.status = status
		self.flags.status_ok = True
		self.save(ignore_permissions=True)  # each action checks its own role first
		self.flags.status_ok = False

	@frappe.whitelist()
	def publish_agenda(self):
		self._staff()
		if not self.agenda:
			frappe.throw(_("Add agenda items first."))
		self.board_pack = build_pack(self)
		self._set_status("Agenda Published")
		for a in self.attendance:
			_notify(a.user, _("Agenda published: {0} on {1}").format(self.title, frappe.format(self.meeting_on, "Datetime")), self)
		return self.status

	@frappe.whitelist()
	def refresh_pack(self):
		self._staff()
		self.board_pack = build_pack(self)
		self.flags.status_ok = True
		self.save()
		return True

	@frappe.whitelist()
	def mark_held(self):
		self._staff()
		if self.status not in ("Planned", "Agenda Published"):
			frappe.throw(_("Only a planned meeting can be marked as held."))
		if not any(cint(a.attended) or cint(a.by_proxy) for a in self.attendance):
			frappe.throw(_("Record attendance first."))
		self._set_status("Held")
		return self.quorum_met

	@frappe.whitelist()
	def approve_minutes(self):
		chair = [m.user for m in current_members(self.board) if m.role == "Chair"]
		if frappe.session.user not in chair and not STAFF & set(frappe.get_roles()):
			frappe.throw(_("Only the chair or the secretary can approve the minutes."), frappe.PermissionError)
		if self.status != "Held":
			frappe.throw(_("Minutes are approved after the meeting is held."))
		if not (self.minutes or "").strip():
			frappe.throw(_("Write the minutes first."))
		for row in self.actions:
			if row.status == "Open" and not row.grc_action and row.owner_user:
				act = frappe.get_doc({"doctype": "GRC Action", "title": row.action[:140], "action_type": "Corrective",
					"priority": "Medium", "status": "Open", "action_owner": row.owner_user, "due_date": row.due_date or add_days(nowdate(), 30),
					"reference_doctype": "GRC Board Meeting", "reference_name": self.name,
					"description": _("Action from {0} ({1}).").format(self.title, self.board)}).insert(ignore_permissions=True)
				row.grc_action = act.name
		self.minutes_approved_by, self.minutes_approved_on = frappe.session.user, now_datetime()
		self._set_status("Minutes Approved")
		return self.status

	@frappe.whitelist()
	def cancel_meeting(self):
		self._staff()
		self._set_status("Cancelled")
		return self.status


def _notify(user, subject, doc):
	if user and frappe.db.exists("User", user):
		frappe.get_doc({"doctype": "Notification Log", "for_user": user, "subject": subject[:140], "type": "Alert",
			"document_type": doc.doctype, "document_name": doc.name}).insert(ignore_permissions=True)


def grc_snapshot():
	"""Live GRC figures for a board pack."""
	def count(dt, flt):
		try:
			return frappe.db.count(dt, flt)
		except Exception:
			return 0

	open_f = ("Open", "Action Planned", "In Remediation", "Pending Validation")
	rows = [
		(_("Open findings, critical or high"), count("GRC Finding", {"status": ["in", open_f], "severity": ["in", ["Critical", "High"]]})),
		(_("Overdue corrective actions"), count("GRC Action", {"status": ["in", ["Open", "In Progress"]], "due_date": ["<", nowdate()]})),
		(_("Risks rated critical or high"), count("GRC Risk", {"residual_rating": ["in", ["Critical", "High"]]})),
		(_("Open regulatory requirements"), count("GRC Compliance Requirement", {"stage": ["not in", ["Closed", "Closed - Not Applicable"]]})),
		(_("Overdue regulatory requirements"), count("GRC Compliance Requirement", {"is_overdue": 1})),
		(_("Failing control checks (last 30 days)"), count("GRC Check Run", {"status": "Fail", "run_on": [">=", add_days(nowdate(), -30)]})),
		(_("Open incidents"), count("GRC Incident", {"status": ["not in", ["Closed", "Resolved"]]})),
		(_("Regulator submissions due in 30 days"), count("GRC Regulatory Submission", {"status": "Planned", "due_date": ["<=", add_days(nowdate(), 30)]})),
	]
	return rows


def build_pack(m):
	parts = [f"<h2>{escape_html(m.title)}</h2><p>{escape_html(m.board)} · {frappe.format(m.meeting_on, 'Datetime')}"
		f"{' · ' + escape_html(m.location) if m.location else ''}</p>", f"<h3>{_('Agenda')}</h3><ol>"]
	for a in m.agenda:
		who = frappe.db.get_value("User", a.presenter, "full_name") if a.presenter else ""
		paper = f' — <a href="{escape_html(a.paper)}">{_("paper")}</a>' if a.paper else ""
		parts.append(f"<li><b>{escape_html(a.item)}</b>{' (' + escape_html(who) + ')' if who else ''}"
			f"{' · ' + str(a.minutes_allotted) + ' ' + _('min') if a.minutes_allotted else ''}"
			f"{' · ' + _('decision required') if cint(a.decision_required) else ''}{paper}</li>")
	parts.append("</ol>")
	if cint(m.include_grc_dashboard):
		parts.append(f"<h3>{_('GRC dashboard')}</h3><p>{_('Figures as of {0}').format(frappe.format(now_datetime(), 'Datetime'))}</p><table class='table table-bordered'>")
		for label, value in grc_snapshot():
			parts.append(f"<tr><td>{escape_html(label)}</td><td style='text-align:right'><b>{value}</b></td></tr>")
		parts.append("</table>")
	open_res = frappe.get_all("GRC Board Resolution", filters={"board": m.board, "status": "Open for Voting"}, fields=["name", "title"])
	if open_res:
		parts.append(f"<h3>{_('Resolutions open for voting')}</h3><ul>" + "".join(f"<li>{escape_html(r.title)} ({r.name})</li>" for r in open_res) + "</ul>")
	return "".join(parts)
