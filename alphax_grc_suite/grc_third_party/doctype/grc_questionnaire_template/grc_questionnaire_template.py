# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class GRCQuestionnaireTemplate(Document):
	def validate(self):
		for q in self.questions:
			if flt(q.weight) <= 0:
				frappe.throw(_("Row {0}: weight must be positive.").format(q.idx))
