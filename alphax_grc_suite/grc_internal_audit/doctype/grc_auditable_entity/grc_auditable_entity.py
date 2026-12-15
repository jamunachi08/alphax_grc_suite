# Copyright (c) 2026, Neotec Integrated Solutions

import frappe  # noqa: F401
from frappe.utils.nestedset import NestedSet

from alphax_grc_suite.internal_audit import universe


class GRCAuditableEntity(NestedSet):
	nsm_parent_field = "parent_grc_auditable_entity"

	def validate(self):
		universe.validate_entity(self)

	def on_update(self):
		super().on_update()
