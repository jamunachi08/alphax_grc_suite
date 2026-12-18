import frappe

from alphax_grc_suite.api.insights import CAT_AR, fmt_date

no_cache = 1

T = {
	"en": {"back": "All insights", "source": "Source", "regulator": "Regulator", "min": "min read", "min1": "min read", "related": "More insights",
		"product": "Product", "demo": "Book a demo", "lang": "العربية", "rights": "AlphaX GRC Suite · Neotec Integrated Solutions",
		"notice": "This summary is for information only and is not legal advice. Check the official text."},
	"ar": {"back": "كل المقالات", "source": "المصدر", "regulator": "الجهة التنظيمية", "min": "دقائق قراءة", "min1": "دقيقة قراءة", "related": "مقالات أخرى",
		"product": "المنتج", "demo": "احجز عرضاً", "lang": "English", "rights": "ألفاإكس للحوكمة · نيوتك للحلول المتكاملة",
		"notice": "هذا الملخص للاطلاع فقط وليس استشارة قانونية. راجع النص الرسمي."},
}


def get_context(context):
	context.no_cache = 1
	fd = frappe.form_dict
	slug = (fd.get("slug") or "").strip()
	name = frappe.db.get_value("GRC Insight Post", {"route_slug": slug, "status": "Published"})
	if not name:
		raise frappe.DoesNotExistError
	p = frappe.get_doc("GRC Insight Post", name)
	lang = "ar" if (fd.get("lang") == "ar" or (not fd.get("lang") and (frappe.local.lang or "").startswith("ar"))) else "en"
	ar = lang == "ar" and bool(p.content_ar)
	context.p = p
	context.lang = lang
	context.dir = "rtl" if lang == "ar" else "ltr"
	context.t = T[lang]
	context.title = (lang == "ar" and p.title_ar) or p.title
	context.summary = (lang == "ar" and p.summary_ar) or p.summary
	from frappe.utils.html_utils import sanitize_html

	context.body = sanitize_html((p.content_ar if ar else p.content) or "")
	context.cover_url = frappe.utils.get_url(p.cover_image) if p.cover_image else None
	context.cat = (lang == "ar" and CAT_AR.get(p.category)) or p.category
	context.date = fmt_date(p.published_on, lang)
	context.other_lang = "en" if lang == "ar" else "ar"
	context.meta = (p.meta_description or context.summary or "")[:300]
	related = frappe.get_all("GRC Insight Post", filters={"status": "Published", "name": ("!=", p.name), "category": p.category},
		fields=["route_slug", "title", "title_ar"], order_by="published_on desc", limit=4)
	context.related = [{"url": f"/grc-insights/{r.route_slug}" + ("?lang=ar" if lang == "ar" else ""), "t": (lang == "ar" and r.title_ar) or r.title} for r in related]
	frappe.db.sql("update `tabGRC Insight Post` set views = coalesce(views, 0) + 1 where name = %s", p.name)
	return context
