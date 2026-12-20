# Copyright (c) 2026, Neotec Integrated Solutions
"""Full-population data analytics over ERP records. Every query runs through frappe.get_list with
the user's own permissions; filters are JSON (never raw SQL) and are checked against the DocType's fields."""

import json
import math
from collections import Counter

import frappe
from frappe import _
from frappe.utils import flt, getdate, now_datetime

MAX_ROWS = 200000
BLOCKED = {"User", "User Permission", "Has Role", "Role", "OAuth Client", "Access Log", "Activity Log", "Version",
	"Email Account", "Social Login Key", "System Settings", "Integration Request", "Error Log", "API Key"}


def _parse(text):
	if not text:
		return {}
	try:
		val = json.loads(text)
	except Exception:
		frappe.throw(_("Filters must be valid JSON."))
	if not isinstance(val, (dict, list)):
		frappe.throw(_("Filters must be a JSON object or list."))
	return val


def _check_fields(doctype, filters):
	meta = frappe.get_meta(doctype)
	valid = {f.fieldname for f in meta.fields} | {"name", "docstatus", "owner", "creation", "modified"}
	keys = filters.keys() if isinstance(filters, dict) else [f[1] if len(f) == 4 else f[0] for f in filters]
	bad = [k for k in keys if k not in valid]
	if bad:
		frappe.throw(_("Unknown field(s) on {0}: {1}").format(doctype, ", ".join(bad)))


def _base_filters(doc):
	f = _parse(doc.population_filters)
	if isinstance(f, dict):
		f = [[doc.source_doctype, k, *(v if isinstance(v, list) and len(v) == 2 else ["=", v])] for k, v in f.items()]
	f = [x if len(x) == 4 else [doc.source_doctype, *x] for x in f]
	if doc.date_field and (doc.period_from or doc.period_to):
		if doc.period_from:
			f.append([doc.source_doctype, doc.date_field, ">=", doc.period_from])
		if doc.period_to:
			f.append([doc.source_doctype, doc.date_field, "<=", doc.period_to])
	return f


def _pct(vals, p):
	if not vals:
		return 0
	k = (len(vals) - 1) * p / 100
	f, c = math.floor(k), math.ceil(k)
	return vals[f] if f == c else vals[f] + (vals[c] - vals[f]) * (k - f)


def run(doc):
	if doc.source_doctype in BLOCKED:
		frappe.throw(_("{0} cannot be analysed here.").format(doc.source_doctype))
	frappe.has_permission(doc.source_doctype, "read", throw=True)
	meta = frappe.get_meta(doc.source_doctype)
	base = _base_filters(doc)
	_check_fields(doc.source_doctype, base)
	fields = ["name"]
	for fn in (doc.date_field, doc.amount_field, *[x.strip() for x in (doc.duplicate_fields or "").split(",") if x.strip()]):
		if fn and fn not in fields:
			if not meta.has_field(fn) and fn not in ("creation", "modified"):
				frappe.throw(_("{0} has no field {1}").format(doc.source_doctype, fn))
			fields.append(fn)
	population = frappe.get_list(doc.source_doctype, filters=base, fields=fields, limit_page_length=MAX_ROWS)
	doc.population_count = len(population)
	exceptions, extra = [], None
	t = doc.test_type
	if t == "Exception Filter":
		ex = _parse(doc.exception_filters)
		if not ex:
			frappe.throw(_("Enter exception filters."))
		exf = [[doc.source_doctype, k, *(v if isinstance(v, list) and len(v) == 2 else ["=", v])] for k, v in ex.items()] if isinstance(ex, dict) else ex
		exf = [x if len(x) == 4 else [doc.source_doctype, *x] for x in exf]
		_check_fields(doc.source_doctype, exf)
		exceptions = frappe.get_list(doc.source_doctype, filters=base + exf, fields=fields, limit_page_length=MAX_ROWS)
	elif t == "Duplicate Detection":
		keys = [x.strip() for x in (doc.duplicate_fields or "").split(",") if x.strip()]
		if not keys:
			frappe.throw(_("Enter the duplicate key fields."))
		groups = Counter(tuple(str(r.get(k) or "").strip().lower() for k in keys) for r in population)
		dup = {k for k, n in groups.items() if n > 1 and any(k)}
		exceptions = [r for r in population if tuple(str(r.get(k) or "").strip().lower() for k in keys) in dup]
	elif t == "Weekend or Holiday Posting":
		weekend = {4, 5}  # Friday, Saturday (KSA)
		holidays = set()
		company_hl = frappe.db.get_value("Company", frappe.defaults.get_global_default("company"), "default_holiday_list") if frappe.db.exists("DocType", "Company") else None
		if company_hl:
			holidays = {getdate(h) for h in frappe.get_all("Holiday", filters={"parent": company_hl}, pluck="holiday_date")}
		exceptions = [r for r in population if r.get(doc.date_field) and (getdate(r.get(doc.date_field)).weekday() in weekend
			or getdate(r.get(doc.date_field)) in holidays)]
	elif t == "Round Amounts":
		exceptions = [r for r in population if flt(r.get(doc.amount_field)) >= 1000 and flt(r.get(doc.amount_field)) % 1000 == 0]
	elif t == "Benford First Digit":
		digits = [int(str(abs(flt(r.get(doc.amount_field)))).lstrip("0.")[0]) for r in population
			if flt(r.get(doc.amount_field)) and str(abs(flt(r.get(doc.amount_field)))).lstrip("0.")[:1].isdigit()]
		digits = [d for d in digits if d > 0]
		n = len(digits) or 1
		obs = Counter(digits)
		dist = []
		mad = 0
		for d in range(1, 10):
			exp_p = math.log10(1 + 1 / d)
			obs_p = obs.get(d, 0) / n
			mad += abs(obs_p - exp_p)
			dist.append({"digit": d, "expected_pct": round(exp_p * 100, 2), "observed_pct": round(obs_p * 100, 2), "count": obs.get(d, 0)})
		mad = mad / 9
		doc.conformity = f"MAD {mad:.4f}: " + ("close conformity" if mad < 0.006 else "acceptable" if mad < 0.012 else
			"marginal" if mad < 0.015 else "nonconformity - investigate")
		worst = sorted(dist, key=lambda x: abs(x["observed_pct"] - x["expected_pct"]), reverse=True)[:2]
		spike = {w["digit"] for w in worst if w["observed_pct"] > w["expected_pct"]}
		exceptions = [r for r in population if flt(r.get(doc.amount_field)) and str(abs(flt(r.get(doc.amount_field)))).lstrip("0.")[:1] in {str(s) for s in spike}]
		extra = dist
	elif t == "Outlier Detection":
		vals = sorted(flt(r.get(doc.amount_field)) for r in population if r.get(doc.amount_field) is not None)
		if len(vals) >= 4:
			q1, q3 = _pct(vals, 25), _pct(vals, 75)
			lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
			exceptions = [r for r in population if r.get(doc.amount_field) is not None and not lo <= flt(r.get(doc.amount_field)) <= hi]
			extra = {"q1": q1, "q3": q3, "lower_fence": lo, "upper_fence": hi}
	elif t == "Aging Analysis":
		from frappe.utils import date_diff, nowdate

		buckets = {"0-30": 0, "31-60": 0, "61-90": 0, "91-180": 0, "181-365": 0, ">365": 0}
		for r in population:
			if not r.get(doc.date_field):
				continue
			days = date_diff(nowdate(), r.get(doc.date_field))
			key = "0-30" if days <= 30 else "31-60" if days <= 60 else "61-90" if days <= 90 else "91-180" if days <= 180 else "181-365" if days <= 365 else ">365"
			buckets[key] += 1
			r["age_days"] = days
		exceptions = [r for r in population if r.get("age_days", 0) > 90]
		extra = buckets
	elif t == "Summary Statistics":
		vals = sorted(flt(r.get(doc.amount_field)) for r in population if r.get(doc.amount_field) is not None)
		if vals:
			n = len(vals)
			mean = sum(vals) / n
			sd = math.sqrt(sum((v - mean) ** 2 for v in vals) / (n - 1)) if n > 1 else 0
			extra = {"count": n, "sum": sum(vals), "mean": round(mean, 2), "median": _pct(vals, 50), "std_dev": round(sd, 2),
				"min": vals[0], "max": vals[-1], "p95": _pct(vals, 95), "zero_or_negative": sum(1 for v in vals if v <= 0)}
			exceptions = [r for r in population if sd and abs(flt(r.get(doc.amount_field)) - mean) > 3 * sd]
	doc.stats_json = json.dumps(extra, default=str, indent=1) if isinstance(extra, dict) else None
	doc.exception_count = len(exceptions)
	doc.exception_rate = round(len(exceptions) / len(population) * 100, 2) if population else 0
	payload = {"exceptions": exceptions[:500]}
	if extra and t == "Benford First Digit":
		payload["benford"] = extra
	doc.results_json = json.dumps(payload, default=str, indent=1)
	doc.last_run_on = now_datetime()
	doc.status = "Run"
	return doc


@frappe.whitelist()
def run_analytic(name):
	doc = frappe.get_doc("GRC Audit Analytic", name)
	doc.check_permission("write")
	run(doc)
	doc.save()
	from alphax_grc_suite.internal_audit import auto_observe

	draft = auto_observe.after_analytic_run(doc)
	return {"draft_observation": draft, "population": doc.population_count, "exceptions": doc.exception_count, "rate": doc.exception_rate, "conformity": doc.conformity}


@frappe.whitelist()
def doctype_fields(doctype):
	frappe.has_permission(doctype, "read", throw=True)
	return [{"fieldname": f.fieldname, "fieldtype": f.fieldtype, "label": f.label, "options": (f.options or "")[:200]}
		for f in frappe.get_meta(doctype).fields if f.fieldtype not in ("Section Break", "Column Break", "Tab Break", "HTML", "Table", "Button")]


def run_scheduled(frequency):
	"""Scheduler: re-run analytics on their schedule; exceptions above the threshold raise a monitoring alert."""
	for name in frappe.get_all("GRC Audit Analytic", filters={"frequency": frequency}, pluck="name"):
		try:
			doc = frappe.get_doc("GRC Audit Analytic", name)
			frappe.set_user(doc.owner if frappe.db.exists("User", doc.owner) else "Administrator")
			run(doc)
			doc.save(ignore_permissions=True)
			frappe.set_user("Administrator")
			from alphax_grc_suite.internal_audit import auto_observe

			auto_observe.after_analytic_run(doc)
			if doc.exception_count > (doc.alert_threshold or 0):
				existing = frappe.db.get_value("GRC Monitoring Alert", {"analytic": doc.name, "status": ["in", ["New", "Investigating"]]})
				if existing:
					a = frappe.get_doc("GRC Monitoring Alert", existing)
					a.transactions = doc.results_json
					a.add_comment("Info", f"Re-run found {doc.exception_count} exception(s)")
					a.save(ignore_permissions=True)
				else:
					frappe.get_doc({"doctype": "GRC Monitoring Alert", "title": f"{doc.title}: {doc.exception_count} exception(s)"[:140],
						"source": "Data Analytic", "analytic": doc.name, "auditable_entity": doc.auditable_entity, "control": doc.control,
						"severity": "Medium", "transactions": doc.results_json, "status": "New"}).insert(ignore_permissions=True)
			frappe.db.commit()
		except Exception:
			frappe.set_user("Administrator")
			frappe.db.rollback()
			frappe.log_error(title=f"Scheduled analytic failed: {name}")


def daily():
	run_scheduled("Daily")


def weekly():
	run_scheduled("Weekly")


def monthly():
	run_scheduled("Monthly")
