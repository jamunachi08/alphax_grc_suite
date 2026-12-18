import frappe
from frappe.utils import cint

from alphax_grc_suite.api.insights import CAT_AR, _localise, published

no_cache = 1
PAGE = 12

T = {
	"en": {"title": "GRC Insights", "lead": "Regulatory updates, guides and product news for governance, risk and compliance in Saudi Arabia and the GCC.",
		"all": "All", "search": "Search insights", "go": "Search", "empty": "No posts yet. Check back soon.", "newer": "Newer", "older": "Older",
		"product": "Product", "demo": "Book a demo", "lang": "العربية", "min": "min read", "min1": "min read", "rights": "AlphaX GRC Suite · Neotec Integrated Solutions"},
	"ar": {"title": "رؤى الحوكمة", "lead": "تحديثات تنظيمية وأدلة وأخبار المنتج في الحوكمة والمخاطر والامتثال في المملكة ودول الخليج.",
		"all": "الكل", "search": "ابحث في المقالات", "go": "بحث", "empty": "لا توجد مقالات بعد. عد قريباً.", "newer": "الأحدث", "older": "الأقدم",
		"product": "المنتج", "demo": "احجز عرضاً", "lang": "English", "min": "دقائق قراءة", "min1": "دقيقة قراءة", "rights": "ألفاإكس للحوكمة · نيوتك للحلول المتكاملة"},
}


def get_context(context):
	context.no_cache = 1
	fd = frappe.form_dict
	lang = "ar" if (fd.get("lang") == "ar" or (not fd.get("lang") and (frappe.local.lang or "").startswith("ar"))) else "en"
	cat = fd.get("category") or None
	q = (fd.get("q") or "").strip()[:80] or None
	page = max(cint(fd.get("page")) or 1, 1)
	rows, more = published(category=cat, q=q, limit=PAGE, start=(page - 1) * PAGE)
	context.posts = [_localise(dict(r), lang) for r in rows]
	context.more = more
	context.page = page
	context.lang = lang
	context.dir = "rtl" if lang == "ar" else "ltr"
	context.t = T[lang]
	context.cat = cat
	context.q = q or ""
	used = frappe.get_all("GRC Insight Post", filters={"status": "Published"}, pluck="category", distinct=True)
	context.categories = [(c, (lang == "ar" and CAT_AR.get(c)) or c) for c in ("Regulatory Update", "Guide", "Product Update", "Event", "Case Study", "News") if c in used]
	context.title = T[lang]["title"]
	context.other_lang = "en" if lang == "ar" else "ar"
	return context
