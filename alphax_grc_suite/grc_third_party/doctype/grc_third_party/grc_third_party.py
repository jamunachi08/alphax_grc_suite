# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe.model.document import Document
from frappe.utils import add_months, flt, getdate

CRIT = {"Low": 1, "Medium": 2, "High": 3, "Critical": 4}
DATA = {"None": 0, "Internal": 1, "Personal Data": 2, "Sensitive Personal Data": 3}
SYS = {None: 0, "": 0, "None": 0, "Remote Support": 1, "Hosted Service": 2, "Privileged": 3}
REVIEW_MONTHS = {"Tier 1": 12, "Tier 2": 12, "Tier 3": 24, "Tier 4": 36}


class GRCThirdParty(Document):
	def validate(self):
		self.compute_risk()

	def compute_risk(self):
		# inherent exposure 0-100 from criticality, data and system access
		exposure = (CRIT.get(self.criticality, 1) / 4 * 50 + DATA.get(self.data_access, 0) / 3 * 30
			+ SYS.get(self.system_access, 0) / 3 * 20)
		self.inherent_tier = "Tier 1" if exposure >= 70 else "Tier 2" if exposure >= 50 else "Tier 3" if exposure >= 30 else "Tier 4"
		if self.hosting_location in ("Outside Kingdom", "Mixed") and DATA.get(self.data_access, 0) >= 2:
			exposure = min(100, exposure + 10)
		if DATA.get(self.data_access, 0) >= 2 and not self.has_dpa:
			exposure = min(100, exposure + 10)
		# residual: assurance (assessment score) offsets up to 60% of exposure
		assurance = flt(self.assessment_score) / 100.0 if self.last_assessed_on else 0
		self.risk_score = round(exposure * (1 - 0.6 * assurance), 1)
		s = self.risk_score
		self.risk_tier = "Critical" if s >= 70 else "High" if s >= 50 else "Medium" if s >= 30 else "Low"
		if self.last_assessed_on and not self.next_assessment_due:
			self.next_assessment_due = add_months(getdate(self.last_assessed_on), REVIEW_MONTHS[self.inherent_tier])
