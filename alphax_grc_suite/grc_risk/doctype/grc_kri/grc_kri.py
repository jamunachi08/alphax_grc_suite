# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_days, add_months, flt, get_url_to_form, getdate, nowdate

RANK = {"Green": 0, "Amber": 1, "Red": 2}
STEP = {"Weekly": (7, 0), "Monthly": (0, 1), "Quarterly": (0, 3)}


class GRCKRI(Document):
	def validate(self):
		worse_high = self.direction != "Lower is Worse"
		if worse_high and flt(self.red_threshold) < flt(self.amber_threshold):
			frappe.throw(_("For 'Higher is Worse', Red must be greater than or equal to Amber."))
		if not worse_high and flt(self.red_threshold) > flt(self.amber_threshold):
			frappe.throw(_("For 'Lower is Worse', Red must be less than or equal to Amber."))
		for row in self.readings:
			row.status = self.status_for(row.value)
		if self.readings:
			latest = sorted(self.readings, key=lambda r: (str(r.reading_date), r.idx))[-1]
			self.current_value, self.current_status, self.last_measured_on = latest.value, latest.status, latest.reading_date
		self.next_reading_due = next_due(self.last_measured_on or self.creation or nowdate(), self.frequency)
		self.reading_overdue = 1 if self.source != "Automated Check" and getdate(self.next_reading_due) < getdate() else 0

	def on_update(self):
		before = self.get_doc_before_save()
		was = before.current_status if before else None
		if self.current_status and RANK.get(self.current_status, 0) > RANK.get(was or "Green", 0):
			alert(self, was)

	def status_for(self, value):
		v, a, r = flt(value), flt(self.amber_threshold), flt(self.red_threshold)
		if self.direction == "Lower is Worse":
			return "Red" if v <= r else "Amber" if v <= a else "Green"
		return "Red" if v >= r else "Amber" if v >= a else "Green"

	def record(self, value, note=None, reading_date=None):
		self.append("readings", {"reading_date": reading_date or nowdate(), "value": value, "note": note})
		self.save(ignore_permissions=True)


def next_due(last, frequency):
	days, months = STEP.get(frequency or "Monthly", (0, 1))
	base = getdate(last)
	return add_days(base, days) if days else add_months(base, months)


def alert(kri, was=None):
	"""A KRI moved into Amber or Red: tell its owner and the linked risk's owner, and log a breach."""
	if kri.notify_on == "Never" or (kri.notify_on == "Red only" and kri.current_status != "Red"):
		return False
	from alphax_grc_suite.tasks import _notify
	from alphax_grc_suite.utils.ledger import record

	risk_owner = frappe.db.get_value("GRC Risk", kri.risk, "risk_owner") if kri.risk else None
	record("KRI Breached", kri.doctype, kri.name, was or "Green", f"{kri.current_status} ({kri.current_value} {kri.unit or ''})".strip(),
		f"{kri.kri_name} moved to {kri.current_status}")
	_notify([kri.kri_owner, risk_owner], _("KRI {0}: {1}").format(kri.current_status, kri.kri_name),
		_("{0} is now {1} at {2} {3} (amber at {4}, red at {5}).{6}<br><a href='{7}'>{8}</a>").format(
			kri.kri_name, kri.current_status, kri.current_value, kri.unit or "", kri.amber_threshold, kri.red_threshold,
			_(" Linked risk: {0}.").format(kri.risk) if kri.risk else "", get_url_to_form(kri.doctype, kri.name), kri.name))
	return True


def daily():
	"""Flag manual KRIs whose next reading is overdue and remind their owners once a week."""
	from alphax_grc_suite.tasks import _notify

	overdue = {}
	for k in frappe.get_all("GRC KRI", filters={"source": ("!=", "Automated Check")},
			fields=["name", "kri_name", "kri_owner", "last_measured_on", "creation", "frequency", "reading_overdue"]):
		due = next_due(k.last_measured_on or k.creation, k.frequency)
		late = 1 if getdate(due) < getdate() else 0
		frappe.db.set_value("GRC KRI", k.name, {"next_reading_due": due, "reading_overdue": late}, update_modified=False)
		if late and k.kri_owner:
			overdue.setdefault(k.kri_owner, []).append(k)
	if getdate().weekday() == 6:  # Sunday, start of the Saudi working week
		for owner, rows in overdue.items():
			_notify([owner], _("{0} key risk indicators need a new reading").format(len(rows)),
				"<br>".join(f"<a href='{get_url_to_form('GRC KRI', k.name)}'>{k.kri_name}</a>" for k in rows))
	return overdue
