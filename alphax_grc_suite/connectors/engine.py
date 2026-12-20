# Copyright (c) 2026, Neotec Integrated Solutions
"""Runs evidence connectors: calls each check's API, applies its rule and posts the result through the evidence
ingest pipeline (checks, runs, findings, evidence, exceptions, KRIs and the ledger)."""

import datetime
import json
import re
import time
import xml.etree.ElementTree as ET

import frappe
from frappe import _
from frappe.utils import get_datetime, now_datetime

from alphax_grc_suite.connectors import auth
from alphax_grc_suite.connectors.catalog import CATALOG, by_title

MAX_PAGES = 10
MAX_SUBREQUESTS = 50
PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")


# ── transport (replaced in tests) ────────────────────────────────────────────
def _http(method, url, headers=None, params=None, json_body=None, data=None):
	import requests

	r = requests.request(method, url, headers=headers, params=params, json=json_body, data=data, timeout=30)
	return r.status_code, dict(r.headers), r.text


def _ldap_search(uri, user, password, base_dn, flt, attributes):
	import ldap3

	server = ldap3.Server(uri, connect_timeout=10)
	conn = ldap3.Connection(server, user=user, password=password, auto_bind=True, receive_timeout=30, read_only=True)
	entries = conn.extend.standard.paged_search(base_dn, flt, attributes=attributes, paged_size=500, generator=False)
	conn.unbind()
	return [e.get("attributes", {}) for e in entries if e.get("type") == "searchResEntry"]


# ── helpers ──────────────────────────────────────────────────────────────────
def fill(text, ctx):
	if not isinstance(text, str):
		return text
	return PLACEHOLDER.sub(lambda m: str(ctx[m.group(1)]) if m.group(1) in ctx else m.group(0), text)


def fill_deep(obj, ctx):
	if isinstance(obj, dict):
		return {k: fill_deep(v, ctx) for k, v in obj.items()}
	if isinstance(obj, list):
		return [fill_deep(v, ctx) for v in obj]
	return fill(obj, ctx)


def get(obj, path):
	if not path:
		return obj
	for part in path.split("."):
		if isinstance(obj, dict):
			obj = obj.get(part)
		elif isinstance(obj, list) and part.isdigit() and int(part) < len(obj):
			obj = obj[int(part)]
		else:
			return None
	return obj


def xml_to_dict(text):
	def conv(el):
		children = list(el)
		if not children:
			return (el.text or "").strip()
		out = {}
		for c in children:
			tag = c.tag.split("}")[-1]
			val = conv(c)
			if tag == "member":
				out.setdefault("_list", []).append(val)
			elif tag in out:
				out[tag] = out[tag] if isinstance(out[tag], list) else [out[tag]]
				out[tag].append(val)
			else:
				out[tag] = val
		if list(out) == ["_list"]:
			return out["_list"]
		return out

	root = ET.fromstring(text)
	return {root.tag.split("}")[-1]: conv(root)}[root.tag.split("}")[-1]]


def _date(v):
	if v in (None, "", "0"):
		return None
	if isinstance(v, (int, float)):
		return datetime.datetime.utcfromtimestamp(v)
	if isinstance(v, datetime.datetime):
		return v.replace(tzinfo=None)
	try:
		return get_datetime(str(v).replace("Z", "").split("+")[0]).replace(tzinfo=None)
	except Exception:
		return None


def _num(v):
	try:
		return float(v)
	except (TypeError, ValueError):
		return None


def check(item, pred):
	"""Evaluate a predicate on one item."""
	if not pred:
		return True
	if "all" in pred:
		return all(check(item, p) for p in pred["all"])
	if "any" in pred:
		return any(check(item, p) for p in pred["any"])
	v, op, want = get(item, pred.get("field")), pred.get("op"), pred.get("value")
	if op == "eq":
		return str(v).lower() == str(want).lower() if isinstance(want, str) else v == want
	if op == "ne":
		return not check(item, dict(pred, op="eq"))
	if op == "in":
		return str(v) in [str(w) for w in want]
	if op == "nin":
		return str(v) not in [str(w) for w in want]
	if op == "true":
		return v is True or str(v).lower() in ("true", "1", "yes", "on")
	if op == "false":
		return not check(item, dict(pred, op="true"))
	if op == "exists":
		return v not in (None, "", [])
	if op in ("gte", "lte"):
		n = _num(v)
		return n is not None and (n >= want if op == "gte" else n <= want)
	if op in ("older_days", "newer_days"):
		d = _date(v)
		if d is None:
			return False
		age = (datetime.datetime.utcnow() - d).days
		return age > want if op == "older_days" else age <= want
	if op == "contains":
		return want in (v or [])
	if op == "not_contains":
		return want not in (v or [])
	if op == "len_lte":
		return len(v if isinstance(v, (list, tuple)) else ([v] if v else [])) <= want
	if op == "ratio_gte":
		n, d = _num(v), _num(get(item, pred.get("den")))
		return bool(n is not None and d) and n / d >= want
	frappe.throw(_("Unknown rule operator: {0}").format(op))


def evaluate(items, rule):
	"""Return (passed, failing items, matched count)."""
	kind = rule.get("kind")
	if kind == "object":
		obj = items[0] if isinstance(items, list) and items else items
		ok = bool(obj) and check(obj, rule.get("test"))
		return ok, ([] if ok else [obj or {}]), 1
	items = items if isinstance(items, list) else ([items] if items else [])
	matched = [i for i in items if check(i, rule.get("where"))]
	if kind == "each":
		bad = [i for i in matched if not check(i, rule.get("test"))]
		return not bad, bad, len(matched)
	if kind == "count_max":
		return len(matched) <= rule.get("max", 0), matched if len(matched) > rule.get("max", 0) else [], len(matched)
	if kind == "count_min":
		ok = len(matched) >= rule.get("min", 1)
		return ok, ([] if ok else [{"_message": _("{0} found, at least {1} required").format(len(matched), rule.get("min", 1))}]), len(matched)
	frappe.throw(_("Unknown rule kind: {0}").format(kind))


# ── fetching ─────────────────────────────────────────────────────────────────
class Client:
	def __init__(self, conn):
		self.conn = conn
		self.key = conn.get_type_key()
		self.defn = CATALOG[self.key]
		extra = conn.extra()
		self.auth_kind = extra.get("auth") if self.defn["auth"] == "configurable" else self.defn["auth"]
		self.ctx = dict(self.defn.get("defaults") or {})
		self.ctx.update({k: v for k, v in extra.items() if isinstance(v, (str, int, float))})
		self.ctx.update({"tenant": conn.tenant or "", "region": conn.region or "us-east-1"})
		base = conn.base_url or extra.get("base_url") or self.defn.get("base_url") or ""
		self.ctx["base_url"] = fill(base, self.ctx).rstrip("/")

	def headers(self):
		c, kind = self.conn, self.auth_kind
		h = dict(self.defn.get("headers") or {})
		if kind == "oauth2":
			token_url = fill(self.defn.get("token_url") or self.conn.extra().get("token_url"), self.ctx)
			tok = auth.oauth2_client_credentials(f"{c.name}:{token_url}", token_url, c.client_id, c.get_password("client_secret"),
				self.defn.get("scope"), http=_http)
			h["Authorization"] = f"Bearer {tok}"
		elif kind == "google":
			tok = auth.google_service_account(c.name, c.get_password("client_secret"), self.defn.get("scope"), c.username or None, http=_http)
			h["Authorization"] = f"Bearer {tok}"
		elif kind == "bearer":
			h["Authorization"] = f"Bearer {c.get_password('api_token')}"
		elif kind == "header":
			fmt = self.defn.get("header_format") or "{token}"
			value = fmt.replace("{token}", c.get_password("api_token", raise_exception=False) or "").replace("{client_id}", c.client_id or "")
			value = value.replace("{secret}", c.get_password("client_secret", raise_exception=False) or "")
			h[self.defn.get("header") or self.conn.extra().get("header") or "Authorization"] = value
		elif kind == "basic":
			h["Authorization"] = auth.basic(c.username, c.get_password("client_secret"))
		elif kind == "headers":
			for k, v in (self.defn.get("headers_tpl") or {}).items():
				h[k] = v.replace("{token}", c.get_password("api_token", raise_exception=False) or "").replace(
					"{secret}", c.get_password("client_secret", raise_exception=False) or "")
		elif kind == "basic_token":
			h["Authorization"] = auth.basic(c.username, c.get_password("api_token"))
		return h

	def _get_json(self, method, url, headers, params=None, body=None):
		status, rh, text = _http(method, url, headers, params, body, None)
		if status >= 400:
			raise ConnectorError(f"{method} {url.split('?')[0]} returned {status}: {text[:200]}")
		return (json.loads(text) if text.strip() else {}), rh

	def fetch(self, test):
		req = fill_deep(test["request"], self.ctx)
		if "aws" in req:
			return get(self._aws(req["aws"]), req.get("items"))
		if "ldap" in req:
			c, l = self.conn, req["ldap"]
			return [{k: (v[0] if isinstance(v, list) and len(v) == 1 and k != "member" else v) for k, v in e.items()}
				for e in _ldap_search(c.tenant, c.username, c.get_password("client_secret"), self.ctx.get("base_dn"), l["filter"], l["attributes"])]
		method = req.get("method", "GET")
		url = self.ctx["base_url"] + req["path"]
		if self.auth_kind == "duo":
			host = self.ctx["base_url"].split("://", 1)[-1].split("/")[0]
			headers = auth.duo_headers(method, host, req["path"], req.get("params"), self.conn.client_id, self.conn.get_password("client_secret"))
		else:
			headers = self.headers()
		body, rh = self._get_json(method, url, headers, req.get("params"), req.get("json"))
		items = get(body, req.get("items")) if req.get("items") else body
		pages = 1
		while isinstance(items, list) and pages < MAX_PAGES:
			nxt = (body.get("@odata.nextLink") or body.get("nextLink")) if isinstance(body, dict) else None
			if not nxt:
				m = re.search(r'<([^>]+)>;\s*rel="next"', rh.get("Link") or rh.get("link") or "")
				nxt = m.group(1) if m else None
			if not nxt:
				break
			body, rh = self._get_json("GET", nxt, headers)
			more = get(body, req.get("items")) if req.get("items") else body
			items = items + (more if isinstance(more, list) else [])
			pages += 1
		sub = req.get("each_request")
		if sub and isinstance(items, list):
			for it in items[:MAX_SUBREQUESTS]:
				path = PLACEHOLDER.sub(lambda m: str(it.get(m.group(1), m.group(0))), sub["path"])
				res, _rh = self._get_json("GET", self.ctx["base_url"] + path, headers)
				it[sub["as"]] = get(res, sub.get("items")) if sub.get("items") else res
			items = items[:MAX_SUBREQUESTS]
		return items

	def _aws(self, a):
		c = self.conn
		body = json.dumps(a["json"]).encode() if "json" in a else b""
		extra = {}
		if a.get("target"):
			extra = {"x-amz-target": a["target"], "content-type": "application/x-amz-json-1.1"}
		elif "json" in a:
			extra = {"content-type": "application/json"}
		extra.update(a.get("headers") or {})
		region = a.get("region") or self.ctx["region"]
		headers, qs = auth.sigv4_headers(a["method"], a["host"], a.get("path", "/"), a.get("query"), body, region, a["service"],
			c.client_id, c.get_password("client_secret"), self.conn.extra().get("session_token"), extra)
		url = f"https://{a['host']}{a.get('path', '/')}" + (f"?{qs}" if qs else "")
		status, _rh, text = _http(a["method"], url, headers, None, None, body or None)
		if status >= 400:
			raise ConnectorError(f"AWS {a['service']} returned {status}: {text[:200]}")
		return xml_to_dict(text) if a.get("format") == "xml" else (json.loads(text) if text.strip() else {})


class ConnectorError(Exception):
	pass


# ── run ──────────────────────────────────────────────────────────────────────
def tests_for(conn):
	key = conn.get_type_key()
	if CATALOG[key]["auth"] == "configurable":
		return conn.extra().get("tests") or []
	return CATALOG[key]["tests"]


def _resource_name(item, path):
	if isinstance(item, dict) and item.get("_message"):
		return item["_message"]
	if path:
		v = get(item, path) if isinstance(item, dict) else None
		if v not in (None, ""):
			return str(v)
	return str(item)[:80] if not isinstance(item, dict) else _("resource")


def run_connector(name, triggered_by="Manual"):
	from alphax_grc_suite.api.ingest import process

	conn = frappe.get_doc("GRC Connector", name)
	client = Client(conn)
	enabled = {r.test_code: r for r in conn.tests}
	started = now_datetime()
	lines, passed, failed, errors = [], 0, 0, 0
	for t in tests_for(conn):
		row = enabled.get(t["code"])
		if row is not None and not row.enabled:
			continue
		t0 = time.time()
		try:
			items = client.fetch(t)
			ok, bad, matched = evaluate(items, t["rule"])
		except Exception as e:
			errors += 1
			msg = str(e)[:300]
			lines.append(f"ERROR {t['code']}: {msg}")
			if row is not None:
				row.last_status, row.last_violations, row.last_run_on = "Error", 0, now_datetime()
			continue
		resource = {"type": f"{CATALOG[conn.get_type_key()]['title']}", "id": f"{conn.name}/{t['code']}"}
		if ok:
			evals = [{"control_framework": "SCF", "control_id": t["scf"], "status": "pass", "severity": t["severity"].lower(),
				"message": f"{t['title']}: {matched} checked. {t.get('refs') or ''}".strip()}]
		else:
			evals = [{"control_framework": "SCF", "control_id": t["scf"], "status": "fail", "severity": t["severity"].lower(),
				"message": f"{t['title']}: {_resource_name(i, t.get('resource'))}. {t.get('refs') or ''}".strip()} for i in bad[:100]]
		doc = {"schema_version": "1.0.0", "source": f"connector-{conn.name}"[:60], "source_version": "alphax-2.10",
			"run_id": f"{conn.name}-{t['code']}-{int(time.time() * 1000)}", "collected_at": str(now_datetime()), "resource": resource,
			"evaluations": evals}
		process(doc)
		passed += 1 if ok else 0
		failed += 0 if ok else 1
		lines.append(f"{'PASS' if ok else 'FAIL'} {t['code']} ({matched} checked, {len(bad)} failing, {int((time.time() - t0) * 1000)} ms)")
		if row is not None:
			row.last_status, row.last_violations, row.last_run_on = ("Pass" if ok else "Fail"), len(bad), now_datetime()
	status = "Failed" if errors and not (passed or failed) else "Partial" if errors else "Success"
	run = frappe.get_doc({"doctype": "GRC Connector Run", "connector": conn.name, "started_on": started, "finished_on": now_datetime(),
		"status": status, "triggered_by": triggered_by, "tests_passed": passed, "tests_failed": failed, "tests_errored": errors,
		"log": "\n".join(lines)}).insert(ignore_permissions=True)
	conn.db_set({"last_run_on": now_datetime(), "last_status": status,
		"last_summary": _("{0} passed, {1} failed, {2} errors").format(passed, failed, errors)}, update_modified=False)
	for r in conn.tests:
		r.db_update()
	return {"run": run.name, "status": status, "passed": passed, "failed": failed, "errors": errors, "log": lines}


def scheduled(frequency):
	for name in frappe.get_all("GRC Connector", filters={"enabled": 1, "schedule": frequency}, pluck="name"):
		try:
			run_connector(name, f"Schedule ({frequency})")
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"Connector {name} failed")


def hourly():
	scheduled("Hourly")


def daily():
	scheduled("Daily")


def weekly():
	scheduled("Weekly")
