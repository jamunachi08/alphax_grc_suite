"""Policy acknowledgement automation: audiences, new joiners, periodic and version re-acknowledgement, SLAs."""

import frappe
from frappe.utils import add_days, add_months, cint, getdate, nowdate

AUDIENCE_DOCTYPE = {"Role": "Role", "Department": "Department", "Designation": "Designation"}


def _staff():
	return set(frappe.get_all("User", filters={"enabled": 1, "user_type": "System User",
		"name": ("not in", ("Administrator", "Guest"))}, pluck="name"))


def audience_users(policy):
	staff = _staff()
	if not policy.get("audience"):
		return staff
	users = set()
	for row in policy.audience:
		if row.audience_type == "Role":
			users |= set(frappe.get_all("Has Role", filters={"role": row.audience, "parenttype": "User"}, pluck="parent"))
		elif frappe.db.exists("DocType", "Employee"):
			field = "department" if row.audience_type == "Department" else "designation"
			users |= {u for u in frappe.get_all("Employee", filters={field: row.audience, "status": "Active",
				"user_id": ("is", "set")}, pluck="user_id") if u}
	return users & staff


def request(policy, user, trigger="Campaign"):
	if frappe.db.exists("GRC Policy Acknowledgement", {"policy": policy.name, "user": user, "status": "Pending"}):
		return None
	doc = frappe.get_doc({
		"doctype": "GRC Policy Acknowledgement", "policy": policy.name, "user": user, "status": "Pending",
		"trigger": trigger, "policy_version": policy.version,
		"due_date": add_days(nowdate(), cint(policy.ack_due_days) or 14),
	}).insert(ignore_permissions=True)
	return doc.name


def launch(policy, trigger="Campaign", users=None):
	if policy.previous_version:
		frappe.db.sql("""update `tabGRC Policy Acknowledgement` set status='Superseded'
			where policy=%s and status='Pending'""", policy.previous_version)
	created = 0
	for u in sorted(users if users is not None else audience_users(policy)):
		if request(policy, u, trigger):
			created += 1
	return created


def _ack_policies():
	return [frappe.get_doc("GRC Policy", n) for n in frappe.get_all("GRC Policy",
		filters={"status": "Published", "requires_acknowledgement": 1}, pluck="name")]


def on_new_user(doc, method=None):
	"""Hook: User.after_insert / Employee.on_update."""
	user = doc.name if doc.doctype == "User" else doc.get("user_id")
	if not user or user in ("Administrator", "Guest"):
		return
	if doc.doctype == "Employee" and not doc.has_value_changed("user_id") and not doc.has_value_changed("department") \
			and not doc.has_value_changed("designation"):
		return
	if frappe.db.get_value("User", user, "user_type") != "System User":
		return
	frappe.enqueue("alphax_grc_suite.utils.acks.onboard", user=user, queue="short", enqueue_after_commit=True,
		now=frappe.flags.in_test or frappe.flags.grc_sync_onboarding)


def onboard(user):
	created = 0
	for p in _ack_policies():
		if cint(p.ack_new_joiners) and user in audience_users(p) and request(p, user, "New Joiner"):
			created += 1
	if frappe.db.exists("DocType", "GRC Training Course"):
		from alphax_grc_suite.grc_governance.doctype.grc_training_course.grc_training_course import assign

		for course in frappe.get_all("GRC Training Course", filters={"mandatory": 1}, pluck="name"):
			assign(course, [user])
	return created


def daily():
	"""Periodic re-acknowledgement, overdue flags and one-time escalation."""
	from alphax_grc_suite.tasks import _manager_of, _notify

	today = getdate()
	for p in _ack_policies():
		months = cint(p.reack_months)
		if not months:
			continue
		cutoff = add_months(today, -months)
		latest = frappe.db.sql("""select user, max(acknowledged_on) last from `tabGRC Policy Acknowledgement`
			where policy=%s and status='Acknowledged' group by user""", p.name, as_dict=True)
		audience = audience_users(p)
		for r in latest:
			if r.user in audience and r.last and getdate(r.last) <= cutoff:
				request(p, r.user, "Periodic")
	frappe.db.sql("""update `tabGRC Policy Acknowledgement` set is_overdue = if(status='Pending' and due_date < %s, 1, 0)""", today)
	for a in frappe.get_all("GRC Policy Acknowledgement", filters={"is_overdue": 1, "escalated_on": ("is", "not set"),
			"status": "Pending"}, fields=["name", "user", "policy_title", "due_date"], limit=500):
		mgr = _manager_of(a.user)
		_notify([a.user] + ([mgr] if mgr else []), frappe._("Overdue policy acknowledgement: {0}").format(a.policy_title),
			frappe._("{0} has not acknowledged '{1}' (due {2}).").format(a.user, a.policy_title, a.due_date))
		frappe.db.set_value("GRC Policy Acknowledgement", a.name, "escalated_on", today, update_modified=False)
	frappe.db.commit()
