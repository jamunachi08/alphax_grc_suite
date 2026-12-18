"""Sector demo packs: load, content, overlap-safe removal.
Run: bench --site <test-site> execute alphax_grc_suite.tests.demo_flow.run"""

import json

import frappe

from alphax_grc_suite.tests.ia_flow import RESULTS, ok, raises


def _snap():
	c = frappe.get_all("GRC Control", fields=["name", "status", "design_effectiveness", "operating_effectiveness", "control_owner"], order_by="name")
	m = frappe.get_all("GRC Control ATTACK Mitigation", fields=["parent", "mitigation"], order_by="parent,mitigation")
	t = frappe.get_all("GRC Threat Technique", fields=["parent", "technique"], order_by="parent,technique")
	return json.dumps([c, m, t], default=str)


def run():
	RESULTS.clear()
	frappe.set_user("Administrator")
	from alphax_grc_suite.setup import sector_demo as SD

	keys = list(SD.PACKS)
	was_loaded = frappe.get_all("GRC Demo Dataset", pluck="name")
	SD.remove(keys)
	base = _snap()

	ok("five sector packs", len(keys) == 5 and {"non_profit", "fintech", "financial", "semi_government", "government"} == set(keys))
	ok("every organisation is marked as demo", all("(Demo)" in p["client"]["client_name"] for p in SD.PACKS.values()))
	listing = SD.packs()
	ok("pack list shows nothing loaded", all(not p["loaded"] for p in listing))

	res = SD.load(keys)
	ok("all packs load", all(r["status"] == "loaded" and r["records"] >= 45 for r in res), [(r["pack"], r.get("records")) for r in res])
	ok("loading twice is a no-op", SD.load(["fintech"])[0]["status"] == "exists")
	for key, p in SD.PACKS.items():
		c = p["client"]["client_code"]
		ok(f"{key}: client with sector", frappe.db.get_value("GRC Client Profile", c, "sector") == p["client"]["sector"])
		ok(f"{key}: risks tagged to client", frappe.db.count("GRC Risk", {"client": c}) == len(p["risks"]))
		a = frappe.get_all("GRC Assessment", filters={"client": c}, fields=["compliance_pct", "not_assessed", "total_items"])
		ok(f"{key}: assessment answered", a and a[0].total_items > a[0].not_assessed and a[0].compliance_pct > 0, a)
		ok(f"{key}: journey in progress", 0 < (frappe.db.get_value("GRC Journey", {"client": c}, "progress") or 0) < 100)
		ok(f"{key}: third parties and contracts", frappe.db.count("GRC Third Party", {"client": c}) == len(p["third_parties"]))
		ok(f"{key}: findings have actions", frappe.db.count("GRC Action", {"client": c}) >= len(p["findings"]))
	camp = frappe.get_all("GRC Assessment Campaign", filters={"title": ["like", "%(Demo)"]}, fields=["avg_compliance", "lowest_target"])
	ok("government campaign rolled up", camp and camp[0].avg_compliance > 0 and camp[0].lowest_target, camp)
	ok("shared library changed while loaded", _snap() != base)

	SD.remove([keys[2], keys[0]])
	ok("remaining packs keep their shared controls", frappe.db.get_value("GRC Control", "AXC-OPS-04", "status") in ("Implemented", "Operating"))
	ok("removed client gone, others stay", not frappe.db.exists("GRC Client Profile", "DEMO-FIN") and frappe.db.exists("GRC Client Profile", "DEMO-GOV"))
	SD.remove(keys)
	ok("library restored exactly after removal in mixed order", _snap() == base)
	for p in SD.PACKS.values():
		c = p["client"]["client_code"]
		left = sum(frappe.db.count(dt, {"client": c}) for dt in ("GRC Risk", "GRC Third Party", "GRC Assessment", "GRC Finding", "GRC Action",
			"GRC Policy", "GRC Incident", "GRC Journey"))
		left += sum(frappe.db.count("GRC Asset", {"name": a[0]}) for a in p["assets"])
		ok(f"nothing left for {c}", left == 0, left)
	ok("no dataset records left", frappe.db.count("GRC Demo Dataset") == 0)

	frappe.set_user("Guest")
	raises("guests cannot load demo data", lambda: SD.load(["fintech"]))
	frappe.set_user("Administrator")
	if was_loaded:
		SD.load(was_loaded)
	frappe.db.commit()
	passed = sum(1 for r in RESULTS if r[0])
	print(f"{passed}/{len(RESULTS)} checks passed")
	return {"passed": passed, "total": len(RESULTS), "failed": [r[1] for r in RESULTS if not r[0]]}
