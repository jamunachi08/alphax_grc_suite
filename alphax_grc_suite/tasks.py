"""Scheduled housekeeping, reminders and digests."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, get_url_to_form, getdate, nowdate

from alphax_grc_suite.utils.scoring import OPEN_ACTION, OPEN_FINDING, settings


def _notify(recipients, subject, message):
	recipients = [r for r in set(recipients or []) if r and r not in ("Administrator", "Guest")]
	if not recipients or not cint(settings().enable_notifications):
		return
	try:
		frappe.sendmail(recipients=recipients, subject=subject, message=message, delayed=True)
	except Exception:
		frappe.log_error(title="GRC notification failed")


def daily_housekeeping():
	"""Refresh derived statuses that depend on today's date."""
	today = nowdate()
	from alphax_grc_suite.grc_compliance.doctype.grc_evidence.grc_evidence import evidence_status

	for ev in frappe.get_all("GRC Evidence", filters={"valid_until": ("is", "set"), "status": ("!=", "Rejected")},
			fields=["name", "valid_until", "review_status", "status"]):
		st = evidence_status(ev.valid_until, ev.review_status)
		if st != ev.status:
			frappe.db.set_value("GRC Evidence", ev.name, "status", st, update_modified=False)

	for dt, open_states, date_field in (
		("GRC Action", OPEN_ACTION[:2], "due_date"),
		("GRC Finding", OPEN_FINDING, "due_date"),
		("GRC Vulnerability", ("Open", "In Remediation"), "due_date"),
		("GRC Evidence Request", ("Open",), "due_date"),
	):
		frappe.db.sql(f"""update `tab{dt}` set is_overdue = if(status in %(s)s and {date_field} < %(t)s, 1, 0)""",
			{"s": open_states, "t": today})
	frappe.db.sql("""update `tabGRC Data Subject Request` set is_overdue = if(status not in ('Completed','Rejected')
		and ifnull(if(status='Extended', extended_due_date, due_date), due_date) < %s, 1, 0)""", today)

	for acc in frappe.get_all("GRC Risk Acceptance", filters={"docstatus": 1, "status": "Approved",
			"valid_until": ("<", today)}, fields=["name", "risk"]):
		frappe.db.set_value("GRC Risk Acceptance", acc.name, "status", "Expired")
		if frappe.db.get_value("GRC Risk", acc.risk, "acceptance") == acc.name:
			frappe.db.set_value("GRC Risk", acc.risk, {"acceptance": None, "status": "Assessed"})
	frappe.db.commit()


def daily_reminders():
	today = getdate()
	soon = add_days(today, 7)
	for a in frappe.get_all("GRC Action", filters={"status": ("in", OPEN_ACTION), "due_date": ("in", (soon, add_days(today, -1)))},
			fields=["name", "title", "action_owner", "due_date"]):
		_notify([a.action_owner], _("GRC action due {0}: {1}").format(a.due_date, a.title),
			_("Action <a href='{0}'>{1}</a> is due on {2}.").format(get_url_to_form("GRC Action", a.name), a.name, a.due_date))
	for p in frappe.get_all("GRC Policy", filters={"status": "Published", "next_review_date": soon},
			fields=["name", "title", "policy_owner"]):
		_notify([p.policy_owner], _("Policy review due: {0}").format(p.title),
			_("Policy <a href='{0}'>{1}</a> is due for review on {2}.").format(get_url_to_form("GRC Policy", p.name), p.name, soon))
	for d in frappe.get_all("GRC Data Subject Request", filters={"status": ("not in", ("Completed", "Rejected")),
			"due_date": ("<=", add_days(today, 5))}, fields=["name", "assigned_to", "due_date", "request_type"]):
		_notify([d.assigned_to] + _role_users("Data Protection Officer"),
			_("Data subject request {0} due {1}").format(d.name, d.due_date),
			_("{0} request <a href='{1}'>{2}</a> must be answered by {3}.").format(
				d.request_type, get_url_to_form("GRC Data Subject Request", d.name), d.name, d.due_date))


def incident_deadlines():
	"""Hourly: escalate breaches approaching the regulator notification deadline."""
	from frappe.utils import add_to_date, now_datetime

	horizon = add_to_date(now_datetime(), hours=24)
	for inc in frappe.get_all("GRC Incident", filters={"regulator_notify_required": 1, "sdaia_notified_on": ("is", "not set"),
			"status": ("!=", "Closed"), "notify_deadline": ("<=", horizon)},
			fields=["name", "title", "notify_deadline", "incident_lead", "deadline_breached"]):
		key = f"grc_inc_alert:{inc.name}:{'breached' if inc.notify_deadline < now_datetime() else 'soon'}"
		if frappe.cache.get_value(key, expires=True):
			continue
		frappe.cache.set_value(key, 1, expires_in_sec=6 * 3600)
		_notify([inc.incident_lead] + _role_users("Data Protection Officer") + _role_users("GRC Manager"),
			_("Breach notification deadline {0}: {1}").format(inc.notify_deadline, inc.title),
			_("Incident <a href='{0}'>{1}</a> must be notified to SDAIA by {2}.").format(
				get_url_to_form("GRC Incident", inc.name), inc.name, inc.notify_deadline))
		if inc.notify_deadline < now_datetime() and not inc.deadline_breached:
			frappe.db.set_value("GRC Incident", inc.name, "deadline_breached", 1)


def weekly_digest():
	from alphax_grc_suite.api.cockpit import kpis, top_risks

	k = kpis()
	risks = top_risks(limit=5)
	body = ["<h3>{0}</h3><ul>".format(_("Weekly GRC digest"))]
	for label, key in ((_("Open risks"), "open_risks"), (_("High/Critical residual risks"), "high_risks"),
			(_("Risks outside appetite"), "outside_appetite"), (_("Overdue findings"), "overdue_findings"),
			(_("Overdue actions"), "overdue_actions"), (_("Failing automated checks"), "checks_failing"),
			(_("Evidence expiring/expired"), "evidence_expiring"), (_("Open incidents"), "open_incidents")):
		body.append(f"<li>{label}: <b>{k.get(key)}</b></li>")
	body.append("</ul><h4>{0}</h4><ol>".format(_("Top residual risks")))
	body += [f"<li>{r.name} · {frappe.utils.escape_html(r.title)} · {r.residual_rating} ({r.residual_score})</li>" for r in risks]
	body.append("</ol>")
	_notify(_role_users(settings().digest_recipients_role or "GRC Manager"), _("GRC weekly digest"), "".join(body))


def _role_users(role):
	return frappe.db.sql_list("""select distinct u.name from `tabUser` u join `tabHas Role` r on r.parent=u.name
		and r.parenttype='User' where r.role=%s and u.enabled=1""", role)


# ── v1.1: escalation, expiries, recurring obligations ─────────────────────

def _manager_of(user):
	if not user or not frappe.db.exists("DocType", "Employee"):
		return None
	mgr_emp = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "reports_to")
	return frappe.db.get_value("Employee", mgr_emp, "user_id") if mgr_emp else None


def escalate_overdue():
	"""Level 1: owner's line manager (Employee.reports_to). Level 2: GRC Managers."""
	from frappe.utils import date_diff

	from alphax_grc_suite.utils.ledger import record

	s = settings()
	first, second = cint(s.escalate_after_days) or 7, cint(s.escalate_second_after_days) or 21
	today = getdate()
	for dt, owner_field, states in (("GRC Action", "action_owner", OPEN_ACTION), ("GRC Finding", "finding_owner", OPEN_FINDING)):
		for d in frappe.get_all(dt, filters={"status": ("in", states), "due_date": ("<", today)},
				fields=["name", "title", owner_field, "due_date", "escalation_level"]):
			late = date_diff(today, d.due_date)
			level = 2 if late >= second else 1 if late >= first else 0
			if level <= cint(d.escalation_level):
				continue
			owner = d.get(owner_field)
			to = [_manager_of(owner)] if level == 1 else _role_users("GRC Manager")
			to = [u for u in to if u] or _role_users("GRC Manager")
			frappe.db.set_value(dt, d.name, {"escalation_level": level, "escalated_on": today}, update_modified=False)
			record("Escalated", dt, d.name, cint(d.escalation_level), level, f"{d.title} — {late} days overdue", {"to": to})
			_notify(to + [owner], _("Escalation (level {0}): {1} is {2} days overdue").format(level, d.name, late),
				_("<a href='{0}'>{1}</a> — {2} — was due {3}.").format(get_url_to_form(dt, d.name), d.name,
					frappe.utils.escape_html(d.title), d.due_date))
	frappe.db.commit()


def expire_exceptions_and_acceptances():
	from alphax_grc_suite.utils.ledger import record

	today = nowdate()
	for e in frappe.get_all("GRC Exception", filters={"docstatus": 1, "status": "Active", "valid_until": ("<", today)},
			fields=["name", "title", "valid_until"]):
		frappe.db.set_value("GRC Exception", e.name, "status", "Expired")
		record("Exception Expired", "GRC Exception", e.name, "Active", "Expired", e.title)
	for a in frappe.get_all("GRC Risk Acceptance", filters={"docstatus": 1, "status": "Expired", "modified": (">=", today)},
			fields=["name", "risk_title"]):
		if not frappe.db.exists("GRC Ledger Entry", {"reference_name": a.name, "event_type": "Acceptance Expired"}):
			record("Acceptance Expired", "GRC Risk Acceptance", a.name, "Approved", "Expired", a.risk_title)
	frappe.db.commit()


def obligation_reminders():
	today = getdate()
	for o in frappe.get_all("GRC Recurring Obligation", filters={"active": 1},
			fields=["name", "title", "next_due", "obligation_owner", "lead_days"]):
		days = (getdate(o.next_due) - today).days
		if days in (cint(o.lead_days) or 14, 1, 0, -1):
			_notify([o.obligation_owner] + _role_users("GRC Manager"),
				_("Compliance obligation due {0}: {1}").format(o.next_due, o.title),
				_("<a href='{0}'>{1}</a> is due on {2}.").format(get_url_to_form("GRC Recurring Obligation", o.name), o.title, o.next_due))


# ── v1.2: daily posture snapshot ──────────────────────────────────────────

def posture_snapshot():
	"""One row per day so the cockpit can show trends. Re-running on the same day updates it."""
	import json

	from alphax_grc_suite.api.cockpit import kpis, readiness_all

	k = kpis()
	ready = readiness_all()
	total_ale = frappe.db.sql("select ifnull(sum(ale_mean),0) from `tabGRC Loss Scenario`")[0][0]
	values = {
		"open_risks": k["open_risks"], "high_risks": k["high_risks"], "outside_appetite": k["outside_appetite"],
		"exposure_index": k.get("exposure_index", 0), "overdue_findings": k["overdue_findings"],
		"control_effectiveness": k["control_effectiveness"],
		"avg_readiness": round(sum(r["score"] for r in ready) / len(ready), 1) if ready else 0,
		"total_ale": total_ale,
		"data": json.dumps({"kpis": k, "readiness": [{"framework": r["framework"], "score": r["score"]} for r in ready]}, default=str),
	}
	name = frappe.db.get_value("GRC Posture Snapshot", {"snapshot_date": nowdate()})
	if name:
		frappe.db.set_value("GRC Posture Snapshot", name, values, update_modified=False)
	else:
		frappe.get_doc({"doctype": "GRC Posture Snapshot", "snapshot_date": nowdate(), **values}).insert(ignore_permissions=True)
	frappe.db.commit()
