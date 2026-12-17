# Copyright (c) 2026, Neotec Integrated Solutions
"""Threat intelligence: known-exploited vulnerabilities, EPSS exploit probability and the MITRE ATT&CK catalogue.

* KEV and EPSS enrich GRC Vulnerability and set a P1–P4 priority, so teams fix what attackers actually use first.
* ATT&CK techniques link to threats; ATT&CK mitigations link to controls. The coverage matrix shows which
  techniques your implemented controls mitigate, and which techniques tied to your threats are uncovered."""

import json
import os
import re

import frappe
from frappe import _
from frappe.utils import cint, flt, getdate, now_datetime

ATTACK_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data", "attack_enterprise.json")
ACTIVE_CONTROL = ("Implemented", "Operating")
VULN_OPEN = ("Open", "In Remediation")
CVE_RE = re.compile(r"^CVE-\d{4}-\d{4,}$", re.I)


DEFAULTS = {"ti_kev_url": "https://raw.githubusercontent.com/cisagov/kev-data/develop/known_exploited_vulnerabilities.json",
	"ti_epss_url": "https://api.first.org/data/v1/epss",
	"ti_attack_url": "https://raw.githubusercontent.com/mitre/cti/master/enterprise-attack/enterprise-attack.json",
	"ti_epss_p1": 0.1, "ti_kev_sla_override": 1, "ti_enabled": 1}


def _settings():
	s = frappe.get_cached_doc("GRC Settings")
	out = frappe._dict({k: s.get(k) for k in DEFAULTS})
	for k, v in DEFAULTS.items():
		if out[k] in (None, ""):
			out[k] = v
	return out


def _get_json(url, timeout=60, params=None):
	import requests

	r = requests.get(url, params=params, timeout=timeout, headers={"User-Agent": "AlphaX-GRC/2.6"})
	r.raise_for_status()
	return r.json()


# ── Prioritisation ───────────────────────────────────────────────────────────
def compute_priority(cvss=None, severity=None, kev=0, ransomware=0, epss=None, asset_critical=0, epss_high=0.1):
	"""Return (priority, score 0–100, basis). Exploitation evidence outranks theoretical severity."""
	cvss = flt(cvss) or {"Critical": 9.5, "High": 7.5, "Medium": 5.0, "Low": 2.0}.get(severity or "", 0)
	epss = flt(epss)
	basis = []
	score = cvss * 5  # 0-50 from severity
	if cint(kev):
		score += 35
		basis.append(_("known exploited"))
	if cint(ransomware):
		score += 5
		basis.append(_("used in ransomware"))
	if epss:
		score += min(epss, 1) * 20
		basis.append(_("EPSS {0}%").format(round(epss * 100, 1)))
	if cint(asset_critical):
		score += 5
		basis.append(_("critical asset"))
	basis.insert(0, _("CVSS {0}").format(round(cvss, 1)) if cvss else _("no CVSS"))
	if cint(kev) or (cvss >= 9 and epss >= epss_high):
		p = "P1 - Act now"
	elif epss >= epss_high or cvss >= 9 or (cvss >= 7 and cint(asset_critical)):
		p = "P2 - High"
	elif cvss >= 4 or epss >= 0.01:
		p = "P3 - Planned"
	else:
		p = "P4 - Low"
	return p, round(min(score, 100), 1), ", ".join(basis)


def enrich_vulnerability(doc, method=None):
	"""before_validate on GRC Vulnerability: link the advisory and set the priority."""
	s = _settings()
	cve = (doc.cve_id or "").strip().upper()
	adv = None
	if cve and CVE_RE.match(cve):
		doc.cve_id = cve
		adv = frappe.db.get_value("GRC Security Advisory", cve,
			["name", "known_exploited", "kev_due_date", "ransomware_use", "epss_score", "epss_percentile"], as_dict=True)
	if adv:
		doc.advisory = adv.name
		doc.known_exploited = adv.known_exploited
		doc.kev_due_date = adv.kev_due_date
		doc.ransomware_use = adv.ransomware_use
		doc.epss_score = adv.epss_score
		doc.epss_percentile = adv.epss_percentile
	else:
		doc.advisory = None
		doc.known_exploited = doc.ransomware_use = 0
		doc.kev_due_date = None
	critical = 0
	if doc.asset:
		critical = cint(frappe.db.get_value("GRC Asset", doc.asset, "criticality") in ("Critical", "High"))
	doc.priority, _score, doc.priority_basis = compute_priority(doc.cvss_score, doc.severity, doc.known_exploited, doc.ransomware_use,
		doc.epss_score, critical, flt(s.ti_epss_p1) or 0.1)


def apply_kev_due(doc, method=None):
	"""validate on GRC Vulnerability, after the SLA date is set: pull it forward to the KEV due date."""
	if cint(_settings().ti_kev_sla_override) and doc.kev_due_date and doc.status in VULN_OPEN:
		if not doc.due_date or getdate(doc.kev_due_date) < getdate(doc.due_date):
			doc.due_date = doc.kev_due_date
			doc.is_overdue = int(getdate(doc.due_date) < getdate())


# ── KEV ──────────────────────────────────────────────────────────────────────
def upsert_kev(feed):
	rows = feed.get("vulnerabilities") or []
	existing = {r.name: r for r in frappe.get_all("GRC Security Advisory", fields=["name", "known_exploited", "kev_due_date"])}
	new = upd = 0
	listed = set()
	for v in rows:
		cve = (v.get("cveID") or "").strip().upper()
		if not CVE_RE.match(cve):
			continue
		listed.add(cve)
		vals = {"vendor": (v.get("vendorProject") or "")[:140], "product": (v.get("product") or "")[:140],
			"advisory_name": (v.get("vulnerabilityName") or "")[:140], "known_exploited": 1,
			"kev_date_added": v.get("dateAdded") or None, "kev_due_date": v.get("dueDate") or None,
			"ransomware_use": 1 if (v.get("knownRansomwareCampaignUse") or "").lower() == "known" else 0,
			"required_action": v.get("requiredAction"), "description": v.get("shortDescription"),
			"cwes": ", ".join(v.get("cwes") or [])[:140], "source": "KEV " + (feed.get("catalogVersion") or ""), "updated_on": now_datetime()}
		if cve in existing:
			frappe.db.set_value("GRC Security Advisory", cve, vals, update_modified=False)
			upd += 1
		else:
			frappe.get_doc(dict(vals, doctype="GRC Security Advisory", cve_id=cve, name=cve)).db_insert()
			new += 1
	# entries removed from the catalogue stop counting as known exploited
	gone = [n for n, r in existing.items() if r.known_exploited and n not in listed]
	for n in gone:
		frappe.db.set_value("GRC Security Advisory", n, "known_exploited", 0, update_modified=False)
	return {"new": new, "updated": upd, "delisted": len(gone), "version": feed.get("catalogVersion")}


def fetch_epss(cves, url=None):
	"""Return {cve: (epss, percentile)} for up to a few thousand CVEs, in batches of 100."""
	url = url or _settings().ti_epss_url or "https://api.first.org/data/v1/epss"
	out, cves = {}, sorted({c.upper() for c in cves if c and CVE_RE.match(c)})
	for i in range(0, len(cves), 100):
		data = _get_json(url, params={"cve": ",".join(cves[i:i + 100])})
		for d in data.get("data") or []:
			out[d["cve"].upper()] = (flt(d.get("epss")), flt(d.get("percentile")))
	return out


def store_epss(scores):
	for cve, (epss, pct) in scores.items():
		if frappe.db.exists("GRC Security Advisory", cve):
			frappe.db.set_value("GRC Security Advisory", cve, {"epss_score": epss, "epss_percentile": pct, "updated_on": now_datetime()},
				update_modified=False)
		else:
			frappe.get_doc({"doctype": "GRC Security Advisory", "name": cve, "cve_id": cve, "epss_score": epss, "epss_percentile": pct,
				"source": "EPSS", "updated_on": now_datetime()}).db_insert()


def refresh_vulnerabilities():
	"""Re-save open vulnerabilities so the advisory link, priority and KEV due date follow the latest intel."""
	n = 0
	for name in frappe.get_all("GRC Vulnerability", filters={"status": ("in", VULN_OPEN)}, pluck="name"):
		doc = frappe.get_doc("GRC Vulnerability", name)
		before = (doc.priority, doc.known_exploited, doc.epss_score, str(doc.due_date))
		try:
			enrich_vulnerability(doc)
			doc.validate()
			apply_kev_due(doc)
		except Exception:
			frappe.log_error(title=f"GRC vulnerability refresh failed: {name}")
			continue
		after = (doc.priority, doc.known_exploited, doc.epss_score, str(doc.due_date))
		doc.db_set({"advisory": doc.advisory, "known_exploited": doc.known_exploited, "kev_due_date": doc.kev_due_date,
			"ransomware_use": doc.ransomware_use, "epss_score": doc.epss_score, "epss_percentile": doc.epss_percentile,
			"priority": doc.priority, "priority_basis": doc.priority_basis, "due_date": doc.due_date, "is_overdue": doc.is_overdue,
			"ti_updated_on": now_datetime()}, update_modified=False)
		n += before != after
	return n


def sync(kev_feed=None, epss_scores=None):
	"""Full sync. Feeds can be passed in (tests, offline import); otherwise they are downloaded."""
	s = _settings()
	msgs = []
	try:
		feed = kev_feed if kev_feed is not None else _get_json(s.ti_kev_url, timeout=120)
		k = upsert_kev(feed)
		msgs.append(_("KEV {0}: {1} new, {2} updated, {3} delisted").format(k["version"] or "", k["new"], k["updated"], k["delisted"]))
	except Exception as e:
		frappe.log_error(title="GRC KEV sync failed")
		msgs.append(_("KEV sync failed: {0}").format(str(e)[:120]))
	try:
		cves = frappe.get_all("GRC Vulnerability", filters={"status": ("in", VULN_OPEN), "cve_id": ("is", "set")}, pluck="cve_id")
		scores = epss_scores if epss_scores is not None else (fetch_epss(cves) if cves else {})
		store_epss(scores)
		msgs.append(_("EPSS scores for {0} CVE(s)").format(len(scores)))
	except Exception as e:
		frappe.log_error(title="GRC EPSS fetch failed")
		msgs.append(_("EPSS fetch failed: {0}").format(str(e)[:120]))
	changed = refresh_vulnerabilities()
	msgs.append(_("{0} vulnerability priorities changed").format(changed))
	result = "; ".join(msgs)
	frappe.db.set_single_value("GRC Settings", {"ti_last_sync": now_datetime(), "ti_last_result": result})
	frappe.db.commit()
	return result


def weekly_sync():
	if cint(_settings().ti_enabled):
		sync()


@frappe.whitelist()
def sync_now():
	frappe.only_for(("GRC Manager", "System Manager"))
	frappe.enqueue("alphax_grc_suite.api.threat_intel.sync", queue="long", timeout=1800)
	return _("Threat intelligence sync queued. The result appears in GRC Settings when it finishes.")


@frappe.whitelist()
def import_kev_file(file_url):
	"""Offline sites: upload the KEV JSON file and import it."""
	frappe.only_for(("GRC Manager", "System Manager"))
	feed = json.loads(frappe.get_doc("File", {"file_url": file_url}).get_content())
	return sync(kev_feed=feed, epss_scores={})


# ── ATT&CK ───────────────────────────────────────────────────────────────────
def stix_to_catalog(bundle):
	"""Convert a MITRE ATT&CK STIX bundle to the compact catalogue the app stores."""
	objs = [o for o in bundle["objects"] if not o.get("revoked") and not o.get("x_mitre_deprecated")]

	def ext(o):
		return next((r for r in o.get("external_references", []) if r.get("source_name") == "mitre-attack"), {})

	def short(t, n=260):
		t = re.sub(r"\(Citation:[^)]*\)", "", t or "")
		t = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", t)
		t = " ".join(re.sub(r"<[^>]+>", "", t).split())
		m = re.match(r"(.+?[.!?])(\s|$)", t)
		s = m.group(1) if m else t
		return s if len(s) <= n else s[: n - 1].rsplit(" ", 1)[0] + "…"

	matrix = next(o for o in objs if o["type"] == "x-mitre-matrix")
	tac = {o["id"]: o for o in objs if o["type"] == "x-mitre-tactic"}
	tactics = [{"id": ext(tac[r])["external_id"], "name": tac[r]["name"], "short": tac[r]["x_mitre_shortname"], "seq": i,
		"url": ext(tac[r]).get("url"), "desc": short(tac[r].get("description"))} for i, r in enumerate(matrix["tactic_refs"], 1)]
	order = [t["id"] for t in tactics]
	short2id = {t["short"]: t["id"] for t in tactics}
	tech = {o["id"]: o for o in objs if o["type"] == "attack-pattern"}
	mit = {o["id"]: o for o in objs if o["type"] == "course-of-action"}
	mit_of = {}
	for r in objs:
		if r["type"] == "relationship" and r.get("relationship_type") == "mitigates" and r["source_ref"] in mit and r["target_ref"] in tech:
			mit_of.setdefault(r["target_ref"], set()).add(ext(mit[r["source_ref"]]).get("external_id"))
	techniques = []
	for sid, o in tech.items():
		xid = ext(o).get("external_id")
		tids = [short2id[p["phase_name"]] for p in o.get("kill_chain_phases", [])
			if p.get("kill_chain_name") == "mitre-attack" and p["phase_name"] in short2id]
		if not xid or not tids:
			continue
		techniques.append({"id": xid, "name": o["name"], "tactics": sorted(tids, key=order.index), "sub": 1 if o.get("x_mitre_is_subtechnique") else 0,
			"parent": xid.split(".")[0] if "." in xid else None, "platforms": o.get("x_mitre_platforms", []),
			"mitigations": sorted(m for m in mit_of.get(sid, []) if m), "url": ext(o).get("url"), "desc": short(o.get("description"))})
	techniques.sort(key=lambda t: (t["id"].split(".")[0], t["sub"], t["id"]))
	mitigations = sorted(({"id": ext(o)["external_id"], "name": o["name"], "url": ext(o).get("url"), "desc": short(o.get("description"))}
		for o in mit.values() if ext(o).get("external_id", "").startswith("M")), key=lambda m: m["id"])
	return {"tactics": tactics, "techniques": techniques, "mitigations": mitigations}


def _upsert(doctype, name, vals):
	if frappe.db.exists(doctype, name):
		frappe.db.set_value(doctype, name, vals, update_modified=False)
		return 0
	doc = frappe.get_doc(dict(vals, doctype=doctype))
	doc.flags.ignore_links = True
	doc.insert(ignore_permissions=True)
	return 1


def load_catalog(cat):
	new = 0
	for t in cat["tactics"]:
		new += _upsert("GRC ATTACK Tactic", t["id"], {"tactic_id": t["id"], "tactic_name": t["name"], "shortname": t["short"],
			"sequence": t["seq"], "description": t.get("desc"), "url": t.get("url")})
	for m in cat["mitigations"]:
		new += _upsert("GRC ATTACK Mitigation", m["id"], {"mitigation_id": m["id"], "mitigation_name": m["name"],
			"description": m.get("desc"), "url": m.get("url")})
	# parents first so sub-techniques can link to them
	for t in sorted(cat["techniques"], key=lambda t: t["sub"]):
		new += _upsert("GRC ATTACK Technique", t["id"], {"technique_id": t["id"], "technique_name": t["name"][:140],
			"primary_tactic": t["tactics"][0], "tactics": ", ".join(t["tactics"]), "is_subtechnique": t["sub"],
			"parent_technique": t.get("parent"), "platforms": ", ".join(t.get("platforms") or []),
			"mitigations": ", ".join(t.get("mitigations") or []), "url": t.get("url"), "description": t.get("desc")})
	return new


@frappe.whitelist()
def load_attack(online=0):
	frappe.only_for(("GRC Manager", "System Manager"))
	cat, src = None, _("bundled catalogue")
	if cint(online):
		try:
			cat = stix_to_catalog(_get_json(_settings().ti_attack_url, timeout=300))
			src = _("MITRE online")
		except Exception:
			frappe.log_error(title="ATT&CK online update failed; using the bundled catalogue")
	if not cat:
		with open(ATTACK_FILE, encoding="utf-8") as f:
			cat = json.load(f)
	new = load_catalog(cat)
	frappe.db.commit()
	summary = _("ATT&CK loaded from {0}: {1} tactics, {2} techniques, {3} mitigations ({4} new records).").format(
		src, len(cat["tactics"]), len(cat["techniques"]), len(cat["mitigations"]), new)
	return {"summary": summary, "new": new}


def coverage():
	"""Per technique: mitigations, which are implemented through controls, coverage level 0–3, threat link."""
	techs = frappe.get_all("GRC ATTACK Technique", fields=["name", "technique_name", "primary_tactic", "tactics", "is_subtechnique",
		"parent_technique", "mitigations"], limit_page_length=0)
	ctrl = frappe.db.sql("""select m.mitigation, c.name, c.status from `tabGRC Control ATTACK Mitigation` m
		join `tabGRC Control` c on c.name = m.parent where m.parenttype = 'GRC Control'""", as_dict=True)
	impl, by_mit = set(), {}
	for r in ctrl:
		by_mit.setdefault(r.mitigation, []).append(r.name)
		if r.status in ACTIVE_CONTROL:
			impl.add(r.mitigation)
	threat = set(frappe.get_all("GRC Threat Technique", filters={"parenttype": "GRC Threat"}, pluck="technique", distinct=True))
	out = {}
	for t in techs:
		mits = [m.strip() for m in (t.mitigations or "").split(",") if m.strip()]
		done = [m for m in mits if m in impl]
		ratio = len(done) / len(mits) if mits else 0
		level = 0 if not done else 3 if ratio >= 1 else 2 if ratio >= 0.5 else 1
		controls = sorted({c for m in mits for c in by_mit.get(m, [])})
		out[t.name] = {"id": t.name, "name": t.technique_name, "tactics": [x.strip() for x in (t.tactics or "").split(",") if x.strip()],
			"sub": t.is_subtechnique, "parent": t.parent_technique, "mitigations": mits, "implemented": done, "level": level,
			"controls": controls, "threat": t.name in threat or (t.parent_technique in threat if t.parent_technique else False)}
	return out


@frappe.whitelist()
def attack_matrix(include_subtechniques=0):
	if not frappe.has_permission("GRC ATTACK Technique", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	cov = coverage()
	tactics = frappe.get_all("GRC ATTACK Tactic", fields=["name", "tactic_name", "tactic_name_ar"], order_by="sequence asc")
	ar = (frappe.local.lang or "").startswith("ar")
	cols = []
	subs = cint(include_subtechniques)
	for ta in tactics:
		items = [c for c in cov.values() if ta.name in c["tactics"] and (subs or not c["sub"])]
		if not subs:
			# a parent counts at the best level of itself or its sub-techniques
			for it in items:
				kids = [c for c in cov.values() if c["parent"] == it["id"]]
				it["_level"] = max([it["level"]] + [k["level"] for k in kids])
				it["_threat"] = it["threat"] or any(k["threat"] for k in kids)
		cells = sorted(({"id": c["id"], "name": c["name"], "level": c.get("_level", c["level"]), "threat": c.get("_threat", c["threat"]),
			"controls": c["controls"]} for c in items), key=lambda c: c["name"])
		cols.append({"id": ta.name, "name": (ar and ta.tactic_name_ar) or ta.tactic_name, "techniques": cells,
			"covered": sum(1 for c in cells if c["level"])})
	uniq = {c["id"]: c for col in cols for c in col["techniques"]}
	covered = sum(1 for c in uniq.values() if c["level"])
	thr = [c for c in uniq.values() if c["threat"]]
	mits = frappe.db.count("GRC ATTACK Mitigation")
	mapped = len(set(frappe.get_all("GRC Control ATTACK Mitigation", filters={"parenttype": "GRC Control"}, pluck="mitigation", distinct=True)))
	with open(ATTACK_FILE, encoding="utf-8") as f:
		attribution = json.load(f).get("attribution")
	return {"tactics": cols, "attribution": attribution, "summary": {"techniques": len(uniq), "covered": covered,
		"covered_pct": round(covered * 100.0 / len(uniq), 1) if uniq else 0, "threat_linked": len(thr),
		"threat_uncovered": sum(1 for c in thr if not c["level"]), "mitigations": mits, "mitigations_mapped": mapped}}


def update_mitigation_controls(doc, method=None):
	"""on_update of GRC Control: keep each mitigation's 'Mapped Controls' list current."""
	mits = set(frappe.get_all("GRC Control ATTACK Mitigation", filters={"parenttype": "GRC Control", "parent": doc.name}, pluck="mitigation"))
	before = doc.get_doc_before_save()
	if before:
		mits |= {r.mitigation for r in before.get("attack_mitigations") or []}
	for m in mits:
		names = frappe.get_all("GRC Control ATTACK Mitigation", filters={"parenttype": "GRC Control", "mitigation": m}, pluck="parent", distinct=True)
		frappe.db.set_value("GRC ATTACK Mitigation", m, "controls", ", ".join(sorted(names)) or None, update_modified=False)
