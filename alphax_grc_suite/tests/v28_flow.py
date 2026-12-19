"""2.8 checks: KSA frameworks, ECC-2 → NCNICC projection, regulatory watch, Insights posts and public pages.
Run: bench --site <test-site> execute alphax_grc_suite.tests.v28_flow.run"""

import frappe
from frappe.utils import add_to_date, now_datetime

from alphax_grc_suite.tests.ia_flow import RESULTS, ok, raises

T = "[V28]"


def _cleanup():
	for n in frappe.get_all("GRC Insight Post", filters={"title": ["like", f"{T}%"]}, pluck="name"):
		frappe.delete_doc("GRC Insight Post", n, force=True, ignore_permissions=True)
	for n in frappe.get_all("GRC Assessment", filters={"title": ["like", f"{T}%"]}, pluck="name"):
		frappe.delete_doc("GRC Assessment", n, force=True, ignore_permissions=True)
	for n in frappe.get_all("GRC Regulatory Change", filters={"title": ["like", f"{T}%"]}, pluck="name"):
		frappe.delete_doc("GRC Regulatory Change", n, force=True, ignore_permissions=True)
	frappe.db.commit()


def _page(path):
	from frappe.website.serve import get_response

	frappe.utils.set_request(method="GET", path="/" + path.split("?")[0])
	frappe.local.form_dict = frappe._dict()
	if "?" in path:
		from urllib.parse import parse_qsl

		frappe.local.form_dict.update(dict(parse_qsl(path.split("?", 1)[1])))
	r = get_response(path.split("?")[0])
	return r.status_code, r.get_data(as_text=True)


def run():
	RESULTS.clear()
	frappe.set_user("Administrator")
	_cleanup()
	from alphax_grc_suite.setup.ksa_catalogs import KSA_FRAMEWORKS

	# ── Frameworks ───────────────────────────────────────────────────────────────
	codes = [f["framework_code"] for f in KSA_FRAMEWORKS]
	ok("14 KSA frameworks added", len(codes) == 14 and all(frappe.db.exists("GRC Framework", c) for c in codes))
	for c in codes:
		n = frappe.db.count("GRC Requirement", {"framework": c, "is_group": 0})
		ok(f"{c} has requirements", n >= 6, n)
	ok("Arabic titles on every new requirement",
		frappe.db.count("GRC Requirement", {"framework": ["in", codes], "title_ar": ["is", "not set"]}) == 0)
	ok("NCNICC rows carry the entity category", "Category B" in (frappe.db.get_value("GRC Requirement",
		{"framework": "NCA-NCNICC-1", "ref_id": "NCN-2-2"}, "description") or ""))

	# ── Crosswalk: ECC-2 results carry to NCNICC ───────────────────────────────
	ms = frappe.get_doc("GRC Requirement Mapping Set", {"title": "ECC-2 to NCNICC (AlphaX)"})
	ok("crosswalk covers every NCNICC requirement", ms.coverage_pct == 100, ms.coverage_pct)
	src = frappe.get_doc({"doctype": "GRC Assessment", "title": f"{T} ECC source", "framework": "NCA-ECC-2", "status": "In Progress"}).insert()
	src.load_requirements(prefill=0)
	src.reload()
	for it in src.items:
		it.status = "Implemented" if it.ref_id in ("2-2", "2-4", "1-3") else ("Partially Implemented" if it.ref_id == "1-1" else it.status)
		if it.status == "Partially Implemented":
			it.justification = "partly"
	src.save()
	res = ms.project(src.name)
	tgt = frappe.get_doc("GRC Assessment", res["target_assessment"])
	tgt.db_set("title", f"{T} NCNICC projected")
	st = {i.ref_id: i.status for i in tgt.items}
	ok("Equal subdomain carries Implemented", st.get("NCN-2-2") == "Implemented" and st.get("NCN-2-4") == "Implemented", st)
	ok("Intersect carries at most Partial", st.get("NCN-1-1") == "Partially Implemented", st.get("NCN-1-1"))

	# ── Regulatory watch ───────────────────────────────────────────────────────
	ok("regulatory watch seeded", frappe.db.count("GRC Regulatory Change", {"source_url": ["like", "https://%"]}) >= 8)
	ok("PDPL draft amendments tracked as a consultation", frappe.db.exists("GRC Regulatory Change",
		{"title": ["like", "%PDPL Implementing Regulations%"], "change_type": "Consultation"}))

	# ── Posts ──────────────────────────────────────────────────────────────────
	from alphax_grc_suite.api import insights as I

	p = frappe.get_doc({"doctype": "GRC Insight Post", "title": f"{T} Draft about ECC", "category": "Guide", "summary": "s",
		"content": "<p>" + "word " * 450 + "</p>"}).insert()
	ok("slug made from title", p.route_slug.startswith("v28-draft-about-ecc"), p.route_slug)
	ok("reading time from words", p.reading_minutes == 3, p.reading_minutes)
	p2 = frappe.get_doc({"doctype": "GRC Insight Post", "title": f"{T} Draft about ECC", "category": "Guide", "summary": "s", "content": "<p>x</p>"}).insert()
	ok("duplicate titles get unique slugs", p2.route_slug != p.route_slug and p2.route_slug.startswith(p.route_slug))
	raises("scheduled post needs a time", lambda: frappe.get_doc({"doctype": "GRC Insight Post", "title": f"{T} sched", "category": "News",
		"status": "Scheduled", "summary": "s", "content": "<p>x</p>"}).insert())
	sch = frappe.get_doc({"doctype": "GRC Insight Post", "title": f"{T} Scheduled", "category": "News", "status": "Scheduled",
		"publish_on": add_to_date(now_datetime(), hours=2), "summary": "s", "content": "<p>x</p>"}).insert()
	ok("future post stays scheduled", sch.status == "Scheduled" and not sch.published_on)
	sch.db_set("publish_on", add_to_date(now_datetime(), minutes=-5))
	from alphax_grc_suite.grc_setup.doctype.grc_insight_post.grc_insight_post import publish_scheduled

	publish_scheduled()
	ok("hourly job publishes due posts", frappe.db.get_value("GRC Insight Post", sch.name, "status") == "Published")
	slug = p.publish_now()
	ok("publish now", frappe.db.get_value("GRC Insight Post", p.name, "status") == "Published" and slug == p.route_slug)

	rc = frappe.get_doc({"doctype": "GRC Regulatory Change", "title": f"{T} New circular", "regulator": "Saudi Central Bank (SAMA)",
		"change_type": "Circular / Guidance", "status": "New", "summary": "A circular on outsourcing.", "source_url": "https://example.com/c"}).insert()
	draft = I.from_regulatory_change(rc.name)
	d = frappe.get_doc("GRC Insight Post", draft)
	ok("post drafted from a regulatory change", d.status == "Draft" and d.regulatory_change == rc.name and "outsourcing" in d.summary)
	ok("second click returns the same draft", I.from_regulatory_change(rc.name) == draft)
	d.db_set("title", f"{T} from change")

	# ── Public API and pages (as a guest) ─────────────────────────────────────
	frappe.cache.delete_value("axg_insights_latest")
	frappe.set_user("Guest")
	lat = I.latest("en", 6)
	ok("guest gets latest posts", len(lat) >= 3 and all(x["url"].startswith("/grc-insights/") for x in lat))
	ok("drafts never listed", not any(x["route_slug"] == d.route_slug for x in lat))
	ar = I.latest("ar", 3)
	ok("Arabic titles and month names", any("ديسمبر" in x["date"] or "نوفمبر" in x["date"] for x in ar) and ar[0]["t"])
	code, html = _page("grc-insights")
	ok("insights list renders", code == 200 and "GRC Insights" in html and "/grc-insights/" in html, code)
	code, html = _page("grc-insights?lang=ar")
	ok("Arabic list renders right-to-left", code == 200 and 'dir="rtl"' in html and "رؤى الحوكمة" in html)
	code, html = _page("grc-insights?category=Guide")
	ok("category filter", code == 200 and "reuse-ecc-for-ncnicc" in html and "pdpl-draft-amendments-2026" not in html)
	code, html = _page("grc-insights?q=PDPL")
	ok("search", code == 200 and "pdpl-draft-amendments-2026" in html)
	code, html = _page("grc-insights/pdpl-draft-amendments-2026")
	ok("post page renders with source", code == 200 and "Main proposals" in html and "akingump.com" in html, code)
	code, html = _page("grc-insights/pdpl-draft-amendments-2026?lang=ar")
	ok("Arabic post page", code == 200 and "أهم المقترحات" in html)
	code, _h = _page(f"grc-insights/{d.route_slug}")
	ok("draft post is not public", code == 404, code)
	code, html = _page("grc-insights/<script>")
	ok("unknown slug is a 404", code == 404, code)
	frappe.set_user("Administrator")
	ok("views counted", (frappe.db.get_value("GRC Insight Post", {"route_slug": "pdpl-draft-amendments-2026"}, "views") or 0) >= 1)

	# 2.8.2: workspaces must load and save on sites without AlphaX Trust
	if "alphax_trust" not in frappe.get_installed_apps():
		from alphax_grc_suite.setup.install import _optional_trust_sidebar

		ws = frappe.get_doc("Workspace", "AlphaX GRC")
		ws.append("links", {"type": "Link", "label": "Trust Answer", "link_type": "DocType", "link_to": "Trust Answer"})
		ws.db_update_all()
		_optional_trust_sidebar()
		ws = frappe.get_doc("Workspace", "AlphaX GRC")
		ok("no AlphaX Trust links without the app", not [l for l in ws.links if (l.link_to or "").startswith("Trust ")])
		counts = []
		for i, l in enumerate(ws.links):
			if l.type == "Card Break":
				n = 0
				for m in ws.links[i + 1:]:
					if m.type == "Card Break":
						break
					n += 1
				counts.append(n == (l.link_count or 0))
		ok("workspace card counts match their links", all(counts))
		bad = []
		for name in set(frappe.get_all("Workspace", filters={"module": ["like", "GRC%"]}, pluck="name") + ["AlphaX GRC"]):
			try:
				frappe.get_doc("Workspace", name).save()
			except Exception as e:
				bad.append(f"{name}: {str(e)[:60]}")
		ok("every GRC workspace saves", not bad, bad)

	frappe.db.commit()
	_cleanup()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] for r in RESULTS if not r[0]]}
