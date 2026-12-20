# Copyright (c) 2026, Neotec Integrated Solutions
"""Board resolutions with voting: only the member can cast their own vote, a declared conflict forces abstention,
and the result needs quorum and a majority of votes cast for or against."""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint, get_datetime, now_datetime

from alphax_grc_suite.grc_governance.doctype.grc_board.grc_board import current_members

STAFF = {"System Manager", "GRC Manager", "GRC Board Secretary"}


class GRCBoardResolution(Document):
	def validate(self):
		before = self.get_doc_before_save()
		if before and not self.flags.vote_ok:
			if before.status != self.status:
				frappe.throw(_("Use the resolution actions to change the status."))
			if before.status in ("Open for Voting", "Passed", "Rejected", "Withdrawn") and (self.resolution_text or "") != (before.resolution_text or ""):
				frappe.throw(_("The text cannot change once voting has opened."))
		self.votes_for = sum(1 for v in self.votes if v.vote == "For")
		self.votes_against = sum(1 for v in self.votes if v.vote == "Against")
		self.abstentions = sum(1 for v in self.votes if v.vote == "Abstain")
		self.not_voted = sum(1 for v in self.votes if not v.vote)

	def _persist(self):
		self.flags.vote_ok = True
		self.save(ignore_permissions=True)
		self.flags.vote_ok = False

	@frappe.whitelist()
	def open_voting(self):
		if not STAFF & set(frappe.get_roles()):
			frappe.throw(_("Only the board secretary or a GRC Manager can open voting."), frappe.PermissionError)
		if self.status != "Draft":
			frappe.throw(_("Only a draft can be opened for voting."))
		self.set("votes", [])
		for m in current_members(self.board, voting_only=True):
			self.append("votes", {"user": m.user, "full_name": m.full_name})
			if frappe.db.exists("User", m.user):
				frappe.get_doc({"doctype": "Notification Log", "for_user": m.user, "type": "Alert", "subject": _("Your vote is needed: {0}").format(self.title)[:140],
					"document_type": self.doctype, "document_name": self.name}).insert(ignore_permissions=True)
		self.status = "Open for Voting"
		self._persist()
		return self.status

	@frappe.whitelist()
	def cast_vote(self, vote, comment=None, conflict=0):
		if self.status != "Open for Voting":
			frappe.throw(_("Voting is not open."))
		if self.voting_deadline and now_datetime() > get_datetime(self.voting_deadline):
			frappe.throw(_("Voting has closed."))
		row = next((v for v in self.votes if v.user == frappe.session.user), None)
		if not row:
			frappe.throw(_("Only voting members of {0} can vote.").format(self.board), frappe.PermissionError)
		if row.vote:
			frappe.throw(_("You have already voted."))
		if vote not in ("For", "Against", "Abstain"):
			frappe.throw(_("Choose For, Against or Abstain."))
		if cint(conflict):
			if not (comment or "").strip():
				frappe.throw(_("Describe the conflict of interest."))
			vote = "Abstain"
		row.vote, row.comment, row.conflict, row.voted_on = vote, comment, cint(conflict), now_datetime()
		self._persist()
		if all(v.vote for v in self.votes):
			self._close()
		return self.status

	@frappe.whitelist()
	def close_voting(self):
		if not STAFF & set(frappe.get_roles()):
			frappe.throw(_("Only the board secretary or a GRC Manager can close voting."), frappe.PermissionError)
		if self.status != "Open for Voting":
			frappe.throw(_("Voting is not open."))
		return self._close()

	def _close(self):
		quorum = frappe.db.get_value("GRC Board", self.board, "quorum_percent") or 50
		cast = sum(1 for v in self.votes if v.vote)
		total = len(self.votes)
		quorum_met = total and cast * 100 >= quorum * total
		for_, against = sum(1 for v in self.votes if v.vote == "For"), sum(1 for v in self.votes if v.vote == "Against")
		self.status = "Passed" if quorum_met and for_ > against else "Rejected"
		self.decided_on = now_datetime()
		self._persist()
		try:
			from alphax_grc_suite.utils.ledger import record

			record("Board Resolution Decided", self.doctype, self.name, None, self.status,
				f"{self.title}: {for_} for, {against} against, {cast - for_ - against} abstained, {total - cast} not voted")
		except Exception:
			pass
		return self.status

	@frappe.whitelist()
	def withdraw(self):
		if not STAFF & set(frappe.get_roles()):
			frappe.throw(_("Only the board secretary or a GRC Manager can withdraw a resolution."), frappe.PermissionError)
		if self.status not in ("Draft", "Open for Voting"):
			frappe.throw(_("A decided resolution cannot be withdrawn."))
		self.status = "Withdrawn"
		self._persist()
		return self.status
