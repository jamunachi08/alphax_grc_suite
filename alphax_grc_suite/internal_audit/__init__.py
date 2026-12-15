"""Internal audit lifecycle: universe, planning, engagements, fieldwork, reporting, follow-up,
continuous monitoring, GIAS quality assurance and the audit committee."""

IA_MANAGERS = {"System Manager", "GRC Manager", "Chief Audit Executive", "Audit Manager"}
CAE_ROLES = {"System Manager", "GRC Manager", "Chief Audit Executive"}
RATING_ORDER = ["Low", "Medium", "High", "Critical"]


def has_any(roles):
	import frappe

	return bool(set(frappe.get_roles()) & set(roles))


def require(roles, what):
	import frappe
	from frappe import _

	if not has_any(roles):
		frappe.throw(_("You are not allowed to {0}. Required role: {1}.").format(what, " / ".join(sorted(roles))), frappe.PermissionError)
