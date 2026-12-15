# Copyright (c) 2026, Neotec Integrated Solutions

from frappe.model.document import Document

from alphax_grc_suite.internal_audit import csa


class GRCSelfAssessmentResponse(Document):
	def validate(self):
		csa.response_validate(self)

	def on_update(self):
		csa.response_on_update(self)


def get_permission_query_conditions(user=None):
	return csa.response_query(user)


def has_permission(doc, ptype=None, user=None):
	return csa.response_permission(doc, ptype, user)
