# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint

OUTSIDE = ("Cloud - Outside Kingdom", "SaaS - Outside Kingdom")


class GRCAsset(Document):
	def validate(self):
		for f in ("confidentiality", "integrity", "availability"):
			v = cint(self.get(f))
			if not 1 <= v <= 5:
				frappe.throw(_("{0} must be between 1 and 5.").format(self.meta.get_label(f)))
		top = max(cint(self.confidentiality), cint(self.integrity), cint(self.availability))
		self.criticality = {5: "Critical", 4: "High", 3: "Medium"}.get(top, "Low")
		if self.contains_sensitive_data:
			self.contains_personal_data = 1
		needs_ksa = self.classification and frappe.db.get_value(
			"GRC Data Classification", self.classification, "in_kingdom_hosting"
		)
		self.residency_issue = 1 if (needs_ksa and self.hosting in OUTSIDE) else 0
		if self.residency_issue:
			frappe.msgprint(
				_("{0} is classified {1}, which requires in-Kingdom hosting, but is hosted {2}.").format(
					self.asset_name, self.classification, self.hosting
				),
				indicator="red",
				title=_("Data residency"),
			)
		if self.parent_asset == self.name:
			frappe.throw(_("An asset cannot be its own parent."))
