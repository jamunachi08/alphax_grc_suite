"""Live GRC content for the AlphaX Trust Center (registered through the `alphax_trust_providers` hook).
Only records explicitly marked public are returned."""

import frappe
from frappe.utils import cint

LOCATION = {"In Kingdom": "Inside Kingdom", "Outside Kingdom": "Outside Kingdom", "Mixed": "Both", "No Data Hosted": None}


def provide(lang="en"):
	ar = lang == "ar"
	s = frappe.get_cached_doc("Trust Center Settings")
	out = {}
	if cint(s.show_readiness):
		from alphax_grc_suite.api.cockpit import readiness_all

		out["readiness"] = [{"title": r.get("title") or r["framework"], "score": r["score"]} for r in readiness_all() if r["score"] > 0]
	if cint(s.show_practices):
		rows = frappe.db.sql("""select domain, count(*) total, sum(status in ('Implemented','Operating')) live
			from `tabGRC Control` where status!='Retired' and ifnull(domain,'')!='' group by domain order by domain""", as_dict=True)
		out["practices"] = [{"area": r.domain, "live": cint(r.live), "total": cint(r.total)} for r in rows]
	if cint(s.show_policies):
		pols = frappe.get_all("GRC Policy", filters={"status": "Published", "publish_on_trust_center": 1},
			fields=["title", "title_ar", "trust_summary", "trust_summary_ar", "version"], order_by="title asc", ignore_permissions=True)
		out["policies"] = [{"title": (p.title_ar if ar and p.title_ar else p.title), "version": p.version,
			"summary": (p.trust_summary_ar if ar and p.trust_summary_ar else p.trust_summary) or ""} for p in pols]
	if cint(s.show_subprocessors):
		tps = frappe.get_all("GRC Third Party", filters={"public_subprocessor": 1, "status": ("in", ("Active", "Onboarding"))},
			fields=["party_name", "subprocessor_purpose", "country", "hosting_location"], order_by="party_name asc", ignore_permissions=True)
		out["subprocessors"] = [{"provider_name": t.party_name, "purpose": t.subprocessor_purpose or "", "country": t.country,
			"location": LOCATION.get(t.hosting_location, t.hosting_location)} for t in tps]
	return out
