# Copyright (c) 2026, Neotec Integrated Solutions
"""Insights (blog) for the public website, plus helpers to write posts quickly."""

import json

import frappe
from frappe import _
from frappe.utils import cint, now_datetime, strip_html

FIELDS = ["name", "title", "title_ar", "route_slug", "category", "tags", "summary", "summary_ar", "cover_image", "published_on",
	"reading_minutes", "featured", "author_name", "regulator"]
CAT_AR = {"Regulatory Update": "تحديث تنظيمي", "Guide": "دليل", "Product Update": "تحديث المنتج", "Event": "فعالية",
	"Case Study": "دراسة حالة", "News": "أخبار"}


AR_MONTHS = ["يناير", "فبراير", "مارس", "أبريل", "مايو", "يونيو", "يوليو", "أغسطس", "سبتمبر", "أكتوبر", "نوفمبر", "ديسمبر"]
CAT_CLS = {"Regulatory Update": "reg", "Guide": "guide", "Product Update": "prod", "Event": "event", "Case Study": "case", "News": "news"}


def fmt_date(value, lang):
	if not value:
		return ""
	d = frappe.utils.getdate(value)
	return f"{d.day} {AR_MONTHS[d.month - 1]} {d.year}" if lang == "ar" else frappe.utils.formatdate(d, "d MMM yyyy")


def _localise(p, lang):
	ar = lang == "ar"
	p["t"] = (ar and p.get("title_ar")) or p.get("title")
	p["s"] = (ar and p.get("summary_ar")) or p.get("summary")
	p["cat"] = (ar and CAT_AR.get(p.get("category"))) or p.get("category")
	p["url"] = f"/grc-insights/{p['route_slug']}" + ("?lang=ar" if ar else "")
	p["date"] = fmt_date(p.get("published_on"), lang)
	p["cls"] = CAT_CLS.get(p.get("category"), "reg")
	return p


def published(category=None, q=None, limit=12, start=0):
	filters = {"status": "Published"}
	if category:
		filters["category"] = category
	or_filters = None
	if q:
		like = f"%{q}%"
		or_filters = {"title": ("like", like), "title_ar": ("like", like), "summary": ("like", like), "tags": ("like", like)}
	rows = frappe.get_all("GRC Insight Post", filters=filters, or_filters=or_filters, fields=FIELDS,
		order_by="featured desc, published_on desc" if not category and not q and not start else "published_on desc",
		limit_start=cint(start), limit_page_length=cint(limit) + 1)
	return rows[: cint(limit)], len(rows) > cint(limit)


@frappe.whitelist(allow_guest=True)
def latest(lang="en", limit=3):
	lang = "ar" if lang == "ar" else "en"
	limit = min(cint(limit) or 3, 6)
	key = f"axg_insights_latest"
	cached = frappe.cache.hget(key, f"{lang}{limit}")
	if cached:
		return cached
	rows, _more = published(limit=limit)
	out = [_localise(dict(r), lang) for r in rows]
	for r in out:
		for k in ("summary", "summary_ar", "title_ar"):
			r.pop(k, None)
	frappe.cache.hset(key, f"{lang}{limit}", out)
	return out


@frappe.whitelist()
def from_regulatory_change(name):
	"""Create a draft post from a regulatory change, ready to edit and publish."""
	if not frappe.has_permission("GRC Insight Post", "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	rc = frappe.get_doc("GRC Regulatory Change", name)
	rc.check_permission("read")
	existing = frappe.db.get_value("GRC Insight Post", {"regulatory_change": name})
	if existing:
		return existing
	summary = strip_html(rc.summary or "").strip() or rc.title
	what = {"New Regulation": "A new regulation", "Amendment": "An amendment", "Circular / Guidance": "New guidance",
		"Consultation": "A public consultation", "Repeal": "A repeal", "Enforcement Action": "An enforcement update"}.get(rc.change_type, "An update")
	content = (f"<p>{frappe.utils.escape_html(summary)}</p>"
		f"<h3>What it means</h3><p>{what} from {frappe.utils.escape_html(rc.regulator or 'the regulator')}"
		+ (f", effective {frappe.utils.formatdate(rc.effective_on)}" if rc.effective_on else "") + ".</p>"
		"<h3>What to do now</h3><ul><li>Check whether it applies to you.</li><li>Run a gap review against your current controls.</li>"
		"<li>Assign owners and dates for the actions.</li></ul>")
	doc = frappe.get_doc({"doctype": "GRC Insight Post", "title": rc.title, "title_ar": rc.title_ar, "category": "Regulatory Update",
		"status": "Draft", "summary": summary[:300], "content": content, "regulator": rc.regulator, "source_url": rc.source_url,
		"regulatory_change": rc.name, "tags": rc.regulator})
	doc.insert()
	return doc.name


@frappe.whitelist()
def ai_draft(name, brief=None):
	"""Ask the configured AI provider for a bilingual draft. The author reviews before publishing."""
	from alphax_grc_suite.utils import llm

	doc = frappe.get_doc("GRC Insight Post", name)
	doc.check_permission("write")
	if not llm.enabled():
		frappe.throw(_("No AI provider is configured. Add one in GRC AI Provider."))
	facts = {"title": doc.title, "category": doc.category, "regulator": doc.regulator, "source_url": doc.source_url,
		"current_summary": doc.summary, "current_content": strip_html(doc.content or "")[:4000], "brief": brief}
	system = ("You write short, accurate GRC articles for compliance leaders in Saudi Arabia. Use only the facts given; do not invent dates, "
		"numbers or requirements. Plain, active sentences. Return JSON with keys: summary, content_html, title_ar, summary_ar, content_html_ar. "
		"content_html uses <p>, <h3>, <ul><li> only, 250-450 words, sections: what changed, who it affects, what to do now.")
	text = llm.chat([{"role": "system", "content": system}, {"role": "user", "content": json.dumps(facts, ensure_ascii=False)}], json_mode=True)
	try:
		data = json.loads(text)
	except Exception:
		frappe.throw(_("The AI reply could not be read. Try again."))
	doc.summary = (data.get("summary") or doc.summary)[:500]
	doc.content = data.get("content_html") or doc.content
	doc.title_ar = data.get("title_ar") or doc.title_ar
	doc.summary_ar = data.get("summary_ar") or doc.summary_ar
	doc.content_ar = data.get("content_html_ar") or doc.content_ar
	doc.save()
	return True


@frappe.whitelist()
def ai_available():
	from alphax_grc_suite.utils import llm

	try:
		return bool(llm.enabled())
	except Exception:
		return False
