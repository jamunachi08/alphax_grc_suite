# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import add_months, cint, getdate, now_datetime, nowdate

from alphax_grc_suite.utils.permissions import is_grc_manager

TRANSITIONS = {
	"submit_for_review": ("Draft", "Under Review"),
	"approve": ("Under Review", "Approved"),
	"reject": ("Under Review", "Draft"),
	"publish": ("Approved", "Published"),
	"retire": ("Published", "Retired"),
}


class GRCPolicy(Document):
	def before_validate(self):
		self.validate_audience()

	def validate(self):
		self.policy_code = (self.policy_code or "").strip().upper()
		if not self.review_months:
			from alphax_grc_suite.utils.scoring import settings

			self.review_months = cint(settings().policy_review_months) or 12
		if self.effective_date and not self.next_review_date:
			self.next_review_date = add_months(getdate(self.effective_date), cint(self.review_months))
		if self.status in ("Approved", "Published") and not self.is_new():
			before = self.get_doc_before_save()
			if before and before.status == self.status:
				for field in ("content", "content_ar", "title", "attachment"):
					if before.get(field) != self.get(field):
						frappe.throw(
							_("{0} is {1}. Create a new version to change its content.").format(
								self.name, self.status
							)
						)

	def _move(self, action):
		src, dst = TRANSITIONS[action]
		if self.status != src:
			frappe.throw(_("Cannot {0} a policy in status {1}.").format(action.replace("_", " "), self.status))
		self.status = dst
		self.flags.ignore_validate_update_after_submit = True
		self.save()
		self.add_comment("Info", _("Status changed to {0}").format(dst))

	@frappe.whitelist()
	def submit_for_review(self):
		self._move("submit_for_review")

	@frappe.whitelist()
	def approve(self):
		user = frappe.session.user
		if self.approver and user != self.approver and not is_grc_manager():
			frappe.throw(_("Only the designated approver or a GRC Manager can approve."))
		if user == self.policy_owner and not is_grc_manager():
			frappe.throw(_("The policy owner cannot approve their own policy."))
		self.approved_by = user
		self.approved_on = now_datetime()
		self._move("approve")

	@frappe.whitelist()
	def reject(self):
		self._move("reject")

	@frappe.whitelist()
	def publish(self):
		if not self.effective_date:
			self.effective_date = nowdate()
		self.next_review_date = add_months(getdate(self.effective_date), cint(self.review_months) or 12)
		self._move("publish")
		from alphax_grc_suite.utils.ledger import record

		record("Policy Published", self.doctype, self.name, self.previous_version, self.version, self.title)
		if self.previous_version and frappe.db.get_value("GRC Policy", self.previous_version, "status") == "Published":
			frappe.db.set_value("GRC Policy", self.previous_version, "status", "Retired")
		if self.requires_acknowledgement and not (self.previous_version and not cint(self.reack_on_new_version)):
			self.launch_acknowledgements("audience", trigger="New Version" if self.previous_version else "Campaign")

	@frappe.whitelist()
	def retire(self):
		self._move("retire")

	@frappe.whitelist()
	def new_version(self, change_summary=None):
		if self.status not in ("Published", "Approved"):
			frappe.throw(_("Only approved or published policies can be re-versioned."))
		new = frappe.copy_doc(self)
		major, _sep, minor = (self.version or "1.0").partition(".")
		new.version = f"{cint(major)}.{cint(minor) + 1}"
		new.status = "Draft"
		new.previous_version = self.name
		new.approved_by = new.approved_on = None
		new.effective_date = new.next_review_date = None
		new.ack_total = new.ack_done = 0
		new.change_summary = change_summary
		new.insert()
		return new.name

	@frappe.whitelist()
	def launch_acknowledgements(self, target="audience", role=None, department=None, trigger="Campaign"):
		"""Create pending acknowledgements. 'audience' uses the policy's Applies To rules."""
		from alphax_grc_suite.utils import acks

		if self.status != "Published":
			frappe.throw(_("Publish the policy before requesting acknowledgements."))
		users = None if target == "audience" else set(_target_users(target, role, department))
		created = acks.launch(self, trigger=trigger, users=users)
		frappe.msgprint(_("{0} acknowledgement requests issued.").format(created), alert=True)
		return created

	def validate_audience(self):
		for row in self.audience:
			row.audience_type = row.audience_type or "Role"
			row.audience_doctype = {"Role": "Role", "Department": "Department", "Designation": "Designation"}[row.audience_type]


def _target_users(target, role=None, department=None):
	base = {"enabled": 1, "user_type": "System User", "name": ("not in", ("Administrator", "Guest"))}
	if target == "role" and role:
		return frappe.get_all("Has Role", filters={"role": role, "parenttype": "User"}, pluck="parent", distinct=True)
	if target == "department" and department:
		return [
			u
			for u in frappe.get_all(
				"Employee", filters={"department": department, "status": "Active", "user_id": ("is", "set")},
				pluck="user_id",
			)
			if u
		]
	return frappe.get_all("User", filters=base, pluck="name")


@frappe.whitelist()
def acknowledge(name):
	"""Called by the staff member from the acknowledgement form or the cockpit."""
	doc = frappe.get_doc("GRC Policy Acknowledgement", name)
	if doc.user != frappe.session.user:
		frappe.throw(_("You can only acknowledge your own policy requests."), frappe.PermissionError)
	doc.status = "Acknowledged"
	doc.save(ignore_permissions=True)
	return doc.acknowledged_on


@frappe.whitelist()
def my_pending_acknowledgements():
	return frappe.get_all(
		"GRC Policy Acknowledgement",
		filters={"user": frappe.session.user, "status": "Pending"},
		fields=["name", "policy", "policy_title", "creation"],
		order_by="creation asc",
	)
