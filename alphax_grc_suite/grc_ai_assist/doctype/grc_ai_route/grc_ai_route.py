# Copyright (c) 2026, Neotec Integrated Solutions

from frappe.model.document import Document


class GRCAIRoute(Document):
	def validate(self):
		from alphax_grc_suite.ai.evals import check_route

		check_route(self)
