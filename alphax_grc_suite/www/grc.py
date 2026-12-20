import frappe

no_cache = 1


def get_context(context):
	context.no_cache = 1
	# Guests need no token (Frappe skips the CSRF check for them); signed-in users reuse their session token.
	token = ""
	if frappe.session.user != "Guest":
		try:
			token = (frappe.session.data or {}).get("csrf_token") or frappe.sessions.get_csrf_token()
		except Exception:
			token = ""
	context.csrf_token = token
	from alphax_grc_suite.utils.brand import brand

	context.brand = brand()
	context.title = context.brand.name
	context.axg_lang = "ar" if (frappe.local.lang or "").startswith("ar") else "en"
	return context
