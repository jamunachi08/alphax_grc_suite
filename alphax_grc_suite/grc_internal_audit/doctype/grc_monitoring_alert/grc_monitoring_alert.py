# Copyright (c) 2026, Neotec Integrated Solutions

from frappe.model.document import Document

from alphax_grc_suite.internal_audit import monitoring


class GRCMonitoringAlert(Document):
	def validate(self):
		monitoring.validate(self)
