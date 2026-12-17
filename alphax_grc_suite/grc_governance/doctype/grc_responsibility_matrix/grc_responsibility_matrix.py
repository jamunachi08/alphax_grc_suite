# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import nowdate


def split(v):
	return [x.strip() for x in (v or "").replace(";", ",").replace("،", ",").split(",") if x.strip()]


class GRCResponsibilityMatrix(Document):
	def validate(self):
		if not self.activities:
			frappe.throw(_("Add at least one activity."))
		actors = []
		for row in self.activities:
			a = split(row.accountable)
			if len(a) != 1:
				frappe.throw(_("Row {0} ({1}): exactly one Accountable is required.").format(row.idx, row.activity))
			r = split(row.responsible)
			if not r:
				frappe.throw(_("Row {0} ({1}): at least one Responsible is required.").format(row.idx, row.activity))
			c, i = split(row.consulted), split(row.informed)
			overlap = (set(c) | set(i)) & (set(r) | set(a))
			if overlap:
				frappe.throw(_("Row {0} ({1}): {2} cannot be Consulted or Informed and also Responsible or Accountable.").format(
					row.idx, row.activity, ", ".join(sorted(overlap))))
			row.accountable = a[0]
			for x in a + r + c + i:
				if x not in actors:
					actors.append(x)
		self.actors = ", ".join(actors)
		if self.status == "Approved" and not self.approved_by:
			self.approved_by = frappe.session.user
			self.approved_on = nowdate()
		if self.status == "Draft":
			self.approved_by = self.approved_on = None

	@frappe.whitelist()
	def grid(self):
		"""Activities × actors with R / A / C / I letters, for the matrix view and print format."""
		actors = split(self.actors)
		rows = []
		for row in self.activities:
			cells = {}
			for letter, field in (("R", "responsible"), ("A", "accountable"), ("C", "consulted"), ("I", "informed")):
				for x in split(row.get(field)):
					cells[x] = (cells.get(x, "") + letter) if letter not in cells.get(x, "") else cells[x]
			rows.append({"activity": row.activity, "activity_ar": row.activity_ar, "cells": [cells.get(a, "") for a in actors]})
		load = {a: sum(1 for r in rows for c in [r["cells"][i]] if "R" in c or "A" in c) for i, a in enumerate(actors)}
		return {"actors": actors, "rows": rows, "load": load}
