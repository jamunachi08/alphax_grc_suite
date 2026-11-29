import frappe
from frappe.utils import cint

no_cache = 1


def get_context(context):
	if not cint(frappe.db.get_single_value("GRC Trust Center Settings", "enabled")):
		raise frappe.DoesNotExistError
	from alphax_grc_suite.api.trust import public_context

	lang = "ar" if frappe.form_dict.get("lang") == "ar" else "en"
	context.trust = public_context(lang)
	context.title = context.trust["title"]
	context.no_breadcrumbs = 1
	context.show_sidebar = 0
	return context
