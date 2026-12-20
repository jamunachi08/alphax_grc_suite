# Copyright (c) 2026, Neotec Integrated Solutions
"""Saudi regulatory circular scanner: reads regulator feeds and pages, records new items once, and opens each as a
regulatory watch item, with AI triage (relevance, bilingual summary, impact) when an AI provider is set."""

import hashlib
import json
import re
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from urllib.parse import urljoin

import frappe
from frappe import _
from frappe.utils import cint, now_datetime


def _http_get(url):
	import requests

	r = requests.get(url, timeout=30, headers={"User-Agent": "AlphaX-GRC-Scanner/2.10", "Accept-Language": "ar,en"})
	return r.status_code, r.text


class _Links(HTMLParser):
	def __init__(self):
		super().__init__()
		self.links, self._href, self._text = [], None, []

	def handle_starttag(self, tag, attrs):
		if tag == "a":
			self._href, self._text = dict(attrs).get("href"), []

	def handle_data(self, data):
		if self._href is not None:
			self._text.append(data)

	def handle_endtag(self, tag):
		if tag == "a" and self._href:
			self.links.append((self._href, " ".join("".join(self._text).split())))
			self._href = None


def parse(source_type, base_url, text):
	items = []
	if source_type == "RSS or Atom feed":
		root = ET.fromstring(text.encode("utf-8") if isinstance(text, str) else text)
		for el in root.iter():
			tag = el.tag.split("}")[-1]
			if tag not in ("item", "entry"):
				continue
			title = link = ""
			for c in el:
				ct = c.tag.split("}")[-1]
				if ct == "title":
					title = (c.text or "").strip()
				elif ct == "link":
					link = (c.text or c.get("href") or "").strip()
			if link:
				items.append((urljoin(base_url, link), title))
	else:
		p = _Links()
		p.feed(text)
		items = [(urljoin(base_url, h), t) for h, t in p.links if h and not h.startswith(("#", "javascript:", "mailto:"))]
	seen, out = set(), []
	for u, t in items:
		if u not in seen:
			seen.add(u)
			out.append((u, t))
	return out


def _triage(src, title, url):
	if not cint(src.use_ai):
		return None
	try:
		from alphax_grc_suite.utils.llm import chat

		text = chat([{"role": "system", "content": "You triage Saudi regulatory publications for a compliance team. Reply in JSON: "
			"{\"relevance\": 0-100, \"summary_en\": one sentence, \"summary_ar\": one sentence in Arabic, \"impact\": \"High|Medium|Low\", "
			"\"change_type\": \"New Regulation|Amendment|Circular / Guidance|Consultation|Enforcement Action|Other\"}. "
			"Judge only from the title and source; do not invent content."},
			{"role": "user", "content": json.dumps({"regulator": src.regulator, "title": title, "url": url})}], json_mode=True, timeout=45)
		return json.loads(text)
	except Exception:
		return None


def scan_source(name):
	src = frappe.get_doc("GRC Regulatory Source", name)
	try:
		status, text = _http_get(src.url)
		if status >= 400:
			raise ValueError(f"HTTP {status}")
		items = parse(src.source_type, src.url, text)
	except Exception as e:
		src.db_set({"last_checked": now_datetime(), "last_status": f"Error: {str(e)[:100]}", "last_new": 0}, update_modified=False)
		return {"new": 0, "error": str(e)[:200]}
	if src.link_pattern:
		rx = re.compile(src.link_pattern, re.I)
		items = [(u, t) for u, t in items if rx.search(u) or rx.search(t or "")]
	first_scan = not frappe.db.exists("GRC Regulatory Source Item", {"source": src.name})
	created = []
	for url, title in items[:200]:
		h = hashlib.sha256(url.encode()).hexdigest()
		if frappe.db.exists("GRC Regulatory Source Item", {"url_hash": h}):
			continue
		item = frappe.get_doc({"doctype": "GRC Regulatory Source Item", "source": src.name, "title": (title or url)[:500], "url": url[:500],
			"url_hash": h, "first_seen": now_datetime()})
		if not first_scan:  # the first scan records the baseline; only later additions open watch items
			tri = _triage(src, title, url) or {}
			rc = frappe.get_doc({"doctype": "GRC Regulatory Change", "title": (title or url)[:140], "regulator": src.regulator,
				"regulator_link": src.regulator, "change_type": tri.get("change_type") if tri.get("change_type") in (
					"New Regulation", "Amendment", "Circular / Guidance", "Consultation", "Enforcement Action") else "Circular / Guidance",
				"status": "New", "source_url": url[:500], "impact_level": tri.get("impact") if tri.get("impact") in ("High", "Medium", "Low") else None,
				"summary": "\n".join(filter(None, [tri.get("summary_en"), tri.get("summary_ar"),
					_("Found by the regulatory scanner ({0}).").format(src.source_name)]))})
			rc.flags.ignore_mandatory = True
			rc.insert(ignore_permissions=True)
			item.regulatory_change, item.relevance = rc.name, cint(tri.get("relevance"))
			created.append(rc.name)
		item.insert(ignore_permissions=True)
	src.db_set({"last_checked": now_datetime(), "last_status": _("Baseline recorded") if first_scan else _("OK"),
		"last_new": len(created)}, update_modified=False)
	return {"new": len(created), "changes": created, "baseline": first_scan, "links": len(items)}


def daily():
	for name in frappe.get_all("GRC Regulatory Source", filters={"enabled": 1}, pluck="name"):
		try:
			scan_source(name)
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"Regulatory source {name} failed")
