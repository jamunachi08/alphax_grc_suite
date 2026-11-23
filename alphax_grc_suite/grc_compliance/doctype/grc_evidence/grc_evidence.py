# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import hashlib

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, cint, getdate

from alphax_grc_suite.utils.scoring import settings


class GRCEvidence(Document):
	def validate(self):
		if not self.attachment and not self.external_url and self.evidence_type != "Automated Check Result":
			frappe.throw(_("Attach a file or provide an external link."))
		if self.has_value_changed("attachment"):
			self.sha256 = file_sha256(self.attachment) if self.attachment else None
			if not self.is_new() and self.review_status == "Accepted":
				self.review_status = "Pending Review"
		if self.review_status in ("Accepted", "Rejected") and self.has_value_changed("review_status"):
			if frappe.session.user == self.collected_by and frappe.session.user != "Administrator":
				frappe.throw(_("Evidence must be reviewed by someone other than the collector."))
			self.reviewer = frappe.session.user
		self.status = evidence_status(self.valid_until, self.review_status)


def evidence_status(valid_until, review_status=None):
	if review_status == "Rejected":
		return "Rejected"
	if not valid_until:
		return "Valid"
	today = getdate()
	vu = getdate(valid_until)
	if vu < today:
		return "Expired"
	if vu <= add_days(today, cint(settings().evidence_warn_days)):
		return "Expiring"
	return "Valid"


def file_sha256(file_url):
	try:
		name = frappe.db.get_value("File", {"file_url": file_url}, "name")
		if not name:
			return None
		content = frappe.get_doc("File", name).get_content()
		if isinstance(content, str):
			content = content.encode()
		return hashlib.sha256(content).hexdigest()
	except Exception:
		frappe.log_error(title="GRC evidence hash failed")
		return None
