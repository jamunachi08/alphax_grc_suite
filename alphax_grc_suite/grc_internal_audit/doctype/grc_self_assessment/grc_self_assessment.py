# Copyright (c) 2026, Neotec Integrated Solutions

from frappe.model.document import Document

from alphax_grc_suite.internal_audit import csa


class GRCSelfAssessment(Document):
	def validate(self):
		csa.campaign_validate(self)
