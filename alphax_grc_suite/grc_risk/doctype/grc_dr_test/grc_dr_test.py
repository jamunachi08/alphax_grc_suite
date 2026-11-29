# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class GRCDRTest(Document):
	def validate(self):
		met = 0
		for r in self.results:
			r.target_rto, r.target_rpo = frappe.db.get_value("GRC Business Impact Analysis", r.bia, ["rto_hours", "rpo_hours"]) or (0, 0)
			ok_rto = flt(r.achieved_rto) <= flt(r.target_rto)
			ok_rpo = r.achieved_rpo in (None, "") or flt(r.achieved_rpo) <= flt(r.target_rpo)
			r.met = int(ok_rto and ok_rpo)
			met += r.met
		if not self.results:
			self.result = None
		else:
			self.result = "Pass" if met == len(self.results) else "Fail" if met == 0 else "Partial"

	def before_submit(self):
		if not self.results:
			frappe.throw(_("Record at least one recovery result."))

	def on_submit(self):
		plan = frappe.get_doc("GRC Continuity Plan", self.plan)
		plan.last_tested_on = self.test_date
		plan.last_test_result = self.result
		plan.flags.ignore_permissions = True
		plan.save()
		n = 0
		for r in self.results:
			if r.met:
				continue
			proc = frappe.db.get_value("GRC Business Impact Analysis", r.bia, "process_name")
			frappe.get_doc({
				"doctype": "GRC Finding", "title": _("DR test missed objectives: {0}").format(proc)[:140],
				"severity": "High", "source_type": "Self-Identified", "source_doctype": self.doctype, "source_name": self.name,
				"control": "AXC-BCM-01" if frappe.db.exists("GRC Control", "AXC-BCM-01") else None,
				"condition": _("Achieved RTO {0} h (target {1} h), RPO {2} h (target {3} h) in a {4}.").format(
					r.achieved_rto, r.target_rto, r.achieved_rpo or "-", r.target_rpo, self.test_type.lower()),
			}).insert(ignore_permissions=True)
			n += 1
		self.db_set("findings_raised", n)
