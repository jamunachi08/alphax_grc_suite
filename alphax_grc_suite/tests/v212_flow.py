# Copyright (c) 2026, Neotec Integrated Solutions
"""2.12 white-label: brand settings drive the website, Insights, desk workspace and reports; no former product name
remains in what users see. Run: bench --site <site> execute alphax_grc_suite.tests.v212_flow.run"""

import frappe

from alphax_grc_suite.tests.ia_flow import RESULTS, ok


def _render(path):
	from frappe.website.serve import get_response

	frappe.local.request = frappe._dict(path=path, method="GET", args={}, url=f"http://x/{path}", headers={}, cookies={})
	frappe.local.form_dict = frappe._dict()
	resp = get_response(path)
	return resp.status_code, resp.get_data(as_text=True)


def run():
	RESULTS.clear()
	frappe.set_user("Administrator")
	from alphax_grc_suite.utils import brand as B

	s = frappe.get_single("GRC Settings")
	saved = {f: s.get(f) for f in B.FIELDS.values()}
	try:
		for f in B.FIELDS.values():
			s.set(f, None)
		s.save(ignore_permissions=True)
		frappe.local._axg_brand = None
		del frappe.local._axg_brand
		b = B.brand()
		ok("default product name is neutral", b.name == "Rasekh GRC" and b.name_ar == "راسخ للحوكمة")
		s.brand_name, s.brand_name_ar, s.vendor_name, s.vendor_email = "Acme Assurance", "أكمي للضمان", "Acme Holding", "grc@acme.sa"
		s.brand_primary_color = "#112233"
		s.save(ignore_permissions=True)
		b = B.brand()
		ok("brand settings apply immediately", b.name == "Acme Assurance" and b.vendor == "Acme Holding" and b.primary == "#112233")
		ok("workspace title follows the brand", frappe.db.get_value("Workspace", "GRC", "title") == "Acme Assurance")
		ok("old workspace retired", not frappe.db.exists("Workspace", "AlphaX GRC"))
		ok("cockpit shows the brand", __import__("alphax_grc_suite.api.cockpit", fromlist=["x"]).settings().brand_name in ("Acme Assurance",))
		code, html = _render("grc")
		ok("website renders on /grc with the customer's brand", code == 200 and '"Acme Assurance"' in html and "grc@acme.sa" in html, code)
		ok("website carries no former product or vendor name in its text", "AlphaX" not in html and "ألفاإكس" not in html)
		ok("old address redirects to /grc", {"source": "/alphax-grc", "target": "/grc"} in frappe.get_hooks("website_redirects"))
		code, html = _render("grc-insights")
		ok("Insights page shows the brand", code == 200 and "Acme Assurance" in html and "Acme Holding" in html and "AlphaX" not in html, code)
		bad = []
		for dt in frappe.get_all("DocType", filters={"module": ["like", "GRC%"]}, pluck="name"):
			meta = frappe.get_meta(dt)
			for df in meta.fields:
				for attr in ("label", "description", "options"):
					v = df.get(attr) or ""
					if "AlphaX" in v and "AlphaX Trust" not in v:
						bad.append(f"{dt}.{df.fieldname}.{attr}")
		ok("no former product name in any field label or description", not bad, bad[:5])
		rows = frappe.db.sql("select count(*) from `tabGRC Framework` where description like %s", ("%AlphaX%",))[0][0]
		ok("stored seed text cleaned", rows == 0)
	finally:
		for f, v in saved.items():
			s.set(f, v)
		s.save(ignore_permissions=True)
		frappe.db.commit()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] for r in RESULTS if not r[0]]}
