# Copyright (c) 2026, Neotec Integrated Solutions
"""White-label brand for this site. Every screen, report, public page and email reads the brand from here, so a
customer's site shows its own product name, company, contact details, logo and colours."""

import frappe

DEFAULT = {"name": "Rasekh GRC", "name_ar": "راسخ للحوكمة", "tagline": "Governance, risk and compliance in one place",
	"tagline_ar": "الحوكمة والمخاطر والامتثال في مكان واحد", "vendor": "Neotec Integrated Solutions", "vendor_ar": "نيوتك للحلول المتكاملة",
	"city": "Riyadh", "city_ar": "الرياض", "email": "info@neotec.ai", "phone": "", "website": "", "logo": "", "favicon": "",
	"primary": "", "accent": "", "powered_by": ""}
FIELDS = {"name": "brand_name", "name_ar": "brand_name_ar", "tagline": "brand_tagline", "tagline_ar": "brand_tagline_ar",
	"vendor": "vendor_name", "vendor_ar": "vendor_name_ar", "city": "vendor_city", "city_ar": "vendor_city_ar", "email": "vendor_email",
	"phone": "vendor_phone", "website": "vendor_website", "logo": "brand_logo", "favicon": "brand_favicon", "primary": "brand_primary_color",
	"accent": "brand_accent_color"}


def brand():
	cached = getattr(frappe.local, "_axg_brand", None)
	if cached is not None:
		return cached
	out = frappe._dict(DEFAULT)
	try:
		doc = frappe.get_cached_doc("GRC Settings")
		for key, field in FIELDS.items():
			val = doc.get(field)
			if val not in (None, ""):
				out[key] = val
		if doc.get("show_powered_by"):
			out.powered_by = doc.get("powered_by_text") or ""
	except Exception:
		pass
	out.display_name = out.name_ar if (frappe.local.lang or "").startswith("ar") and out.name_ar else out.name
	frappe.local._axg_brand = out
	return out


def clear_cache(doc=None, method=None):
	if hasattr(frappe.local, "_axg_brand"):
		del frappe.local._axg_brand
	apply_to_desk()


def apply_to_desk():
	"""Show the brand as the title of the main workspace."""
	try:
		b = brand()
		if frappe.db.exists("Workspace", "GRC"):
			frappe.db.set_value("Workspace", "GRC", "title", b.name, update_modified=False)
	except Exception:
		frappe.log_error(title="Brand could not be applied to the workspace")


def boot_session(bootinfo):
	bootinfo.grc_brand = brand()
