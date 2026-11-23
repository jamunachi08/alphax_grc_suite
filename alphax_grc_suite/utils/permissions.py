import frappe

GRC_ROLES = (
	"System Manager", "GRC Manager", "GRC Analyst", "GRC Viewer", "Risk Owner",
	"Control Owner", "Internal Auditor", "Data Protection Officer",
)


def has_app_permission():
	return bool(set(frappe.get_roles()) & set(GRC_ROLES))


def is_grc_manager(user=None):
	roles = set(frappe.get_roles(user))
	return bool(roles & {"System Manager", "GRC Manager"})
