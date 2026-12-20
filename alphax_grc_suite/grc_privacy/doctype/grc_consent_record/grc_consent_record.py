# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, cint, getdate, now_datetime, nowdate


class GRCConsentRecord(Document):
	def before_insert(self):
		p = frappe.get_doc("GRC Consent Purpose", self.purpose)
		if not cint(p.active):
			frappe.throw(_("Consent purpose {0} is not active.").format(self.purpose))
		self.purpose_version = p.version
		self.given_on = self.given_on or now_datetime()
		if cint(p.expires_after_days):
			self.expires_on = add_days(getdate(self.given_on), cint(p.expires_after_days))
		if cint(p.require_explicit) and not (self.proof or "").strip():
			frappe.throw(_("Explicit consent needs proof of how it was given."))
		self.status = "Given"

	def validate(self):
		before = self.get_doc_before_save()
		if before:
			for f in ("purpose", "subject_id", "given_on", "proof", "purpose_version"):
				if (self.get(f) or None) != (before.get(f) or None):
					frappe.throw(_("A consent record cannot be changed. Record a new one."))
			if before.status in ("Withdrawn", "Expired") and self.status == "Given":
				frappe.throw(_("A withdrawn or expired consent cannot be revived. Record new consent."))
			if self.status == "Withdrawn" and not self.withdrawn_on:
				self.withdrawn_on = now_datetime()

	def on_trash(self):
		frappe.throw(_("Consent records are kept as proof and cannot be deleted."))


def expire():
	for name in frappe.get_all("GRC Consent Record", filters={"status": "Given", "expires_on": ["<", nowdate()]}, pluck="name"):
		frappe.db.set_value("GRC Consent Record", name, "status", "Expired")
