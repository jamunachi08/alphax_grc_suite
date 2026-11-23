# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_to_date, cint, get_datetime, now_datetime

from alphax_grc_suite.utils.scoring import settings


class GRCIncident(Document):
	def validate(self):
		if self.incident_type == "Personal Data Breach":
			self.personal_data_involved = 1
		if self.personal_data_involved and self.severity in ("Critical", "High", "Medium"):
			self.regulator_notify_required = 1
		if self.regulator_notify_required and self.detected_on:
			self.notify_deadline = add_to_date(get_datetime(self.detected_on), hours=cint(settings().breach_notify_hours))
		else:
			self.notify_deadline = None
		self.deadline_breached = int(bool(
			self.notify_deadline and (
				(self.sdaia_notified_on and get_datetime(self.sdaia_notified_on) > get_datetime(self.notify_deadline))
				or (not self.sdaia_notified_on and now_datetime() > get_datetime(self.notify_deadline))
			)
		))
		if self.status == "Contained" and not self.contained_on:
			self.contained_on = now_datetime()
		if self.status == "Closed":
			if self.regulator_notify_required and not self.sdaia_notified_on:
				frappe.throw(_("Record the SDAIA notification time before closing this breach."))
			if not (self.root_cause or "").strip():
				frappe.throw(_("Root cause is required to close an incident."))
			self.closed_on = self.closed_on or now_datetime()

	@frappe.whitelist()
	def hours_remaining(self):
		if not self.notify_deadline or self.sdaia_notified_on:
			return None
		return round((get_datetime(self.notify_deadline) - now_datetime()).total_seconds() / 3600.0, 1)
