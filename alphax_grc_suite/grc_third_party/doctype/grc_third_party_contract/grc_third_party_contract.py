# Copyright (c) 2026, Neotec Integrated Solutions

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, cint, getdate, nowdate


class GRCThirdPartyContract(Document):
	def validate(self):
		if self.start_date and self.end_date and getdate(self.end_date) < getdate(self.start_date):
			frappe.throw(_("End date cannot be before the start date."))
		if not cint(self.is_outsourcing):
			self.is_material = 0
		self.set_status()
		self.gaps = ", ".join(self.safeguard_gaps()) or None

	def set_status(self):
		if self.status in ("Draft", "Terminated") and not self.flags.recompute_status:
			return
		if not self.end_date:
			self.status = "Active"
		elif getdate(self.end_date) < getdate(nowdate()):
			self.status = "Expired"
		elif getdate(add_days(self.end_date, -(cint(self.notice_days) or 0))) <= getdate(nowdate()):
			self.status = "Expiring"
		else:
			self.status = "Active"

	def safeguard_gaps(self):
		gaps = []
		critical = self.service_criticality in ("High", "Critical")
		if cint(self.is_outsourcing) or critical:
			if not cint(self.has_sla):
				gaps.append(_("no service levels"))
			if not cint(self.right_to_audit):
				gaps.append(_("no right to audit"))
			if not cint(self.security_clauses):
				gaps.append(_("no security clauses"))
		if cint(self.is_outsourcing) and critical and not cint(self.exit_plan):
			gaps.append(_("no exit plan"))
		if cint(self.is_material) and not self.regulator_notified_on:
			gaps.append(_("regulator not notified"))
		if self.data_location in ("Outside Kingdom", "Mixed") and cint(self.is_outsourcing):
			gaps.append(_("data hosted outside the Kingdom"))
		return gaps

	def on_update(self):
		# keep the third party's contract end date in step with its latest active contract
		end = frappe.db.sql("""select max(end_date) from `tabGRC Third Party Contract`
			where third_party = %s and status in ('Active','Expiring')""", self.third_party)[0][0]
		if end:
			frappe.db.set_value("GRC Third Party", self.third_party, "contract_end", end, update_modified=False)


def daily_status_refresh():
	"""Move contracts between Active / Expiring / Expired as dates pass, and warn owners at the notice date."""
	from alphax_grc_suite.tasks import _notify, _role_users

	today = getdate(nowdate())
	for c in frappe.get_all("GRC Third Party Contract", filters={"status": ("in", ("Active", "Expiring"))},
		fields=["name", "contract_title", "third_party", "end_date", "notice_days", "status", "contract_owner", "auto_renew"]):
		if not c.end_date:
			continue
		notice = getdate(add_days(c.end_date, -(cint(c.notice_days) or 0)))
		new = "Expired" if getdate(c.end_date) < today else "Expiring" if notice <= today else "Active"
		if new != c.status:
			frappe.db.set_value("GRC Third Party Contract", c.name, "status", new, update_modified=False)
		if notice == today or (new == "Expired" and c.status != "Expired"):
			who = [c.contract_owner] if c.contract_owner else _role_users("GRC Manager")
			msg = _("Contract {0} with {1} ends on {2}.").format(c.contract_title, c.third_party, frappe.utils.formatdate(c.end_date))
			if c.auto_renew and new != "Expired":
				msg += " " + _("It renews automatically unless notice is given today.")
			_notify(who, _("Contract notice: {0}").format(c.contract_title), msg)
