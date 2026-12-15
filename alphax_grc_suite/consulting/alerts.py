# Copyright (c) 2026, Neotec Integrated Solutions
"""Scheduled alerts: Aramco CCC certificate renewals and incident updates, third-party reassessments, expiring exceptions
and risk acceptances. Each alert records that it was sent so it is not repeated."""

import frappe
from frappe import _
from frappe.utils import add_days, date_diff, get_datetime, get_url_to_form, getdate, now_datetime

from alphax_grc_suite.tasks import _notify, _role_users


def _client_team(client):
	users = []
	if client:
		users.append(frappe.db.get_value("GRC Client Profile", client, "lead_consultant"))
	return [u for u in users if u] + _role_users("GRC Manager")


# ── Aramco CCC certificates: 180 / 90 / 30 days and expiry ───────────────────

STAGES = (("expired", None, 0, "last_expired_alert_sent"), ("30", 0, 30, "last_30day_alert_sent"),
	("90", 30, 90, "last_90day_alert_sent"), ("180", 90, 180, "last_180day_alert_sent"))


def aramco_certificate_renewals():
	if not frappe.db.exists("DocType", "GRC Aramco Certificate"):
		return
	today = getdate()
	for c in frappe.get_all("GRC Aramco Certificate", filters={"status": ("!=", "Revoked"), "expiry_date": ("is", "set")},
			fields=["name", "client", "third_party_profile", "certificate_number", "expiry_date", "status", "renewal_status",
				"last_180day_alert_sent", "last_90day_alert_sent", "last_30day_alert_sent", "last_expired_alert_sent"]):
		days = date_diff(c.expiry_date, today)
		status = "Expired" if days < 0 else "Expiring Soon" if days <= 90 else c.status
		updates = {"days_to_expiry": days, "renewal_kickoff_date": add_days(c.expiry_date, -180)}
		if c.status in ("Active", "Expiring Soon", "Expired") and status != c.status:
			updates["status"] = status
		if c.renewal_status == "Not Renewing":
			frappe.db.set_value("GRC Aramco Certificate", c.name, updates, update_modified=False)
			continue
		for stage, lo, hi, flag in STAGES:
			hit = days < 0 if stage == "expired" else lo < days <= hi if lo else 0 <= days <= hi
			if hit:
				if not c.get(flag):
					who = c.third_party_profile or c.certificate_number or c.name
					subject = (_("Aramco CCC certificate expired: {0}").format(who) if stage == "expired"
						else _("Aramco CCC certificate expires in {0} days: {1}").format(days, who))
					body = _("Certificate <a href='{0}'>{1}</a> ({2}) expires on {3}. Renewal status: {4}.").format(
						get_url_to_form("GRC Aramco Certificate", c.name), c.certificate_number or c.name, who, c.expiry_date,
						_(c.renewal_status or "Not Started"))
					_notify(_client_team(c.client), subject, body)
					updates[flag] = today
				break
		frappe.db.set_value("GRC Aramco Certificate", c.name, updates, update_modified=False)


# ── Aramco incident notifications: interim updates due ───────────────────────

def aramco_incident_escalation():
	if not frappe.db.exists("DocType", "GRC Aramco Incident Notification"):
		return
	now = now_datetime()
	for i in frappe.get_all("GRC Aramco Incident Notification", filters={"notification_status": ("not in", ("Finalized", "Draft")),
			"next_update_due_on": ("<", now)}, fields=["name", "incident_title", "client", "next_update_due_on"]):
		key = f"axg-aramco-inc-{i.name}-{get_datetime(i.next_update_due_on).strftime('%Y%m%d%H')}"
		if frappe.cache.get_value(key, expires=True):
			continue
		_notify(_client_team(i.client), _("Aramco incident update overdue: {0}").format(i.incident_title),
			_("The next update to Aramco for <a href='{0}'>{1}</a> was due {2}.").format(
				get_url_to_form("GRC Aramco Incident Notification", i.name), i.incident_title, i.next_update_due_on))
		frappe.cache.set_value(key, 1, expires_in_sec=7 * 24 * 3600)


def aramco_incident_on_update(doc, method=None):
	before = doc.get_doc_before_save()
	if before and before.notification_status != doc.notification_status:
		_notify(_client_team(doc.client), _("Aramco incident {0}: {1}").format(doc.incident_title, _(doc.notification_status)),
			_("<a href='{0}'>{1}</a> is now {2}.").format(get_url_to_form(doc.doctype, doc.name), doc.incident_title,
				_(doc.notification_status)))


# ── Third parties, exceptions, risk acceptances: reminders before the date ───

def third_party_reviews():
	today = getdate()
	for days in (30, 7):
		for t in frappe.get_all("GRC Third Party", filters={"status": ("!=", "Offboarded"), "next_assessment_due": add_days(today, days)},
				fields=["name", "party_name", "relationship_owner", "risk_tier"]):
			_notify([t.relationship_owner] + _role_users("GRC Manager"),
				_("Third-party reassessment due in {0} days: {1}").format(days, t.party_name),
				_("<a href='{0}'>{1}</a> ({2} risk) is due for reassessment on {3}.").format(
					get_url_to_form("GRC Third Party", t.name), t.party_name, _(t.risk_tier or "-"), add_days(today, days)))


def expiring_exceptions():
	soon = add_days(getdate(), 14)
	for e in frappe.get_all("GRC Exception", filters={"status": "Active", "valid_until": soon}, fields=["name", "title", "requested_by"]):
		_notify([e.requested_by] + _role_users("GRC Manager"), _("Exception expires in 14 days: {0}").format(e.title),
			_("<a href='{0}'>{1}</a> expires on {2}. Renew it or plan the fix.").format(get_url_to_form("GRC Exception", e.name),
				e.title, soon))
	for a in frappe.get_all("GRC Risk Acceptance", filters={"docstatus": 1, "status": "Approved", "valid_until": soon},
			fields=["name", "risk", "requested_by"]):
		_notify([a.requested_by] + _role_users("GRC Manager"), _("Risk acceptance expires in 14 days: {0}").format(a.risk),
			_("<a href='{0}'>{1}</a> expires on {2}.").format(get_url_to_form("GRC Risk Acceptance", a.name), a.name, soon))


def daily():
	for fn in (aramco_certificate_renewals, aramco_incident_escalation, third_party_reviews, expiring_exceptions):
		try:
			fn()
		except Exception:
			frappe.log_error(title=f"AlphaX GRC daily alert failed: {fn.__name__}")


# ── Evidence rules evaluated when an ERPNext record is saved ─────────────────

CACHE_KEY = "axg_realtime_rule_doctypes"


def realtime_doctypes():
	val = frappe.cache.get_value(CACHE_KEY, expires=True)
	if val is None:
		val = frappe.get_all("GRC Evidence Rule", filters={"is_active": 1, "evaluate_on_save": 1}, pluck="source_doctype", distinct=True) \
			if frappe.db.exists("DocType", "GRC Evidence Rule") else []
		frappe.cache.set_value(CACHE_KEY, val, expires_in_sec=3600)
	return set(val)


def on_record_save(doc, method=None):
	"""doc_events hook for ERPNext records. Costs one cache read unless an active real-time rule targets this DocType."""
	if frappe.flags.in_install or frappe.flags.in_migrate or frappe.flags.in_patch or doc.doctype not in realtime_doctypes():
		return
	for rule in frappe.get_all("GRC Evidence Rule", filters={"is_active": 1, "evaluate_on_save": 1, "source_doctype": doc.doctype},
			pluck="name"):
		frappe.db.savepoint("axg_realtime_rule")
		try:
			frappe.get_doc("GRC Evidence Rule", rule).evaluate(trigger_type="Real-time Save", record_name=doc.name)
		except Exception:
			# never block the user's save: undo this rule's partial writes and log
			frappe.db.rollback(save_point="axg_realtime_rule")
			frappe.log_error(title=f"Real-time evidence rule {rule} failed on {doc.doctype} {doc.name}"[:140])


def clear_rule_cache(doc=None, method=None):
	frappe.cache.delete_value(CACHE_KEY)
