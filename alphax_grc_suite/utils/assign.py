# Copyright (c) 2026, Neotec Integrated Solutions
"""Assign a record to a user as part of app logic (e.g. an evidence request raised for a control owner).

The user who triggered the action may not be able to read the new record themselves, so the standard endpoint's
permission check would block the assignment. Frappe's internal helper accepts ignore_permissions; fall back to the
public function on versions without it."""

try:
	from frappe.desk.form.assign_to import _add as _frappe_add
except ImportError:  # pragma: no cover
	_frappe_add = None
from frappe.desk.form.assign_to import add as _public_add


def assign(args):
	if _frappe_add:
		return _frappe_add(args, ignore_permissions=True)
	return _public_add(args)
