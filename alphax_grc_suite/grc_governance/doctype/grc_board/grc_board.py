# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import getdate, nowdate

FULL_ACCESS = {"System Manager", "GRC Manager", "GRC Board Secretary"}


def current_members(board, voting_only=False):
	b = frappe.get_doc("GRC Board", board) if isinstance(board, str) else board
	today = getdate(nowdate())
	return [m for m in b.members if (not m.to_date or getdate(m.to_date) >= today) and (not voting_only or m.voting)]


class GRCBoard(Document):
	def validate(self):
		users = [m.user for m in self.members]
		if len(users) != len(set(users)):
			frappe.throw(_("A member is listed twice."))
		if not any(m.role == "Chair" for m in self.members):
			frappe.throw(_("Name the chair."))
		if not [m for m in self.members if m.voting]:
			frappe.throw(_("At least one member must vote."))


def _board_filter(user):
	if FULL_ACCESS & set(frappe.get_roles(user)):
		return None
	boards = frappe.get_all("GRC Board Member", filters={"user": user, "parenttype": "GRC Board"}, pluck="parent")
	return boards


def board_query(user=None):
	boards = _board_filter(user or frappe.session.user)
	if boards is None:
		return ""
	return "`tabGRC Board`.name in ({0})".format(", ".join(frappe.db.escape(b) for b in boards) or "''")


def meeting_query(user=None):
	boards = _board_filter(user or frappe.session.user)
	if boards is None:
		return ""
	return "`tabGRC Board Meeting`.board in ({0})".format(", ".join(frappe.db.escape(b) for b in boards) or "''")


def resolution_query(user=None):
	boards = _board_filter(user or frappe.session.user)
	if boards is None:
		return ""
	return "`tabGRC Board Resolution`.board in ({0})".format(", ".join(frappe.db.escape(b) for b in boards) or "''")


def has_board_permission(doc, ptype=None, user=None):
	boards = _board_filter(user or frappe.session.user)
	if boards is None:
		return True
	board = doc.name if doc.doctype == "GRC Board" else doc.board
	return board in boards
