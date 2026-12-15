# Copyright (c) 2026, Neotec Integrated Solutions
"""Report Studio: run GRC Report Definitions.

Builder definitions (source DocType, filters, group-by, aggregate) run through frappe.get_list, so a viewer only
aggregates rows they could open. Built-in definitions cover measures a single group-by cannot express."""

import json

import frappe
from frappe import _
from frappe.utils import cint, flt, get_datetime, getdate, now_datetime

GROUPABLE = {"Select", "Link", "Data", "Date", "Check", "Autocomplete"}
NUMERIC = {"Int", "Float", "Currency", "Percent", "Duration"}
EDITOR_ROLES = ("System Manager", "GRC Manager", "GRC Analyst", "Chief Audit Executive", "Audit Manager")


def _app_modules():
	from alphax_grc_suite.utils.permissions import has_app_permission

	if not has_app_permission():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	return set(frappe.get_all("Module Def", filters={"app_name": "alphax_grc_suite"}, pluck="name"))


def _assert_doctype(doctype):
	if not doctype or not frappe.db.exists("DocType", doctype):
		frappe.throw(_("DocType {0} does not exist.").format(doctype))
	if frappe.db.get_value("DocType", doctype, "module") not in _app_modules():
		frappe.throw(_("Report Studio reports only on AlphaX GRC records."))
	if frappe.db.get_value("DocType", doctype, "istable"):
		frappe.throw(_("Choose a main record type, not a table."))
	frappe.has_permission(doctype, "read", throw=True)


@frappe.whitelist()
def doctypes():
	mods = _app_modules()
	out = frappe.get_all("DocType", filters={"module": ("in", list(mods)), "istable": 0, "issingle": 0}, pluck="name", order_by="name")
	return [d for d in out if frappe.has_permission(d, "read")]


@frappe.whitelist()
def field_options(doctype):
	_assert_doctype(doctype)
	meta = frappe.get_meta(doctype)
	g, n, c = [], [], []
	for df in meta.fields:
		if df.get("hidden") or df.fieldname in ("amended_from", "naming_series"):
			continue
		e = {"fieldname": df.fieldname, "label": _(df.label or df.fieldname), "fieldtype": df.fieldtype}
		if df.fieldtype in GROUPABLE:
			g.append(e)
		if df.fieldtype in NUMERIC:
			n.append(e)
		if df.fieldtype not in ("Section Break", "Column Break", "Tab Break", "HTML", "Table", "Table MultiSelect", "Text Editor",
				"Code", "Long Text", "Text", "Attach", "Attach Image", "Button"):
			c.append(e)
	return {"groupable": g, "numeric": n, "columns": c}


def _filters(raw):
	if not raw:
		return []
	try:
		parsed = json.loads(raw) if isinstance(raw, str) else raw
	except ValueError:
		frappe.throw(_("Filters must be valid JSON."))
	if not isinstance(parsed, (list, dict)):
		frappe.throw(_("Filters must be a JSON object or list."))
	return parsed


def _default_columns(doctype):
	meta = frappe.get_meta(doctype)
	cols = ["name"]
	if meta.title_field and meta.title_field != "name":
		cols.append(meta.title_field)
	for df in meta.fields:
		if df.get("in_list_view") and df.fieldname not in cols and df.fieldtype not in ("Section Break", "Column Break", "Table"):
			cols.append(df.fieldname)
		if len(cols) >= 7:
			break
	return cols


def _labels(doctype, cols):
	meta = frappe.get_meta(doctype)
	return [{"fieldname": c, "label": _("ID") if c == "name" else _((meta.get_field(c) or frappe._dict(label=c)).label)} for c in cols]


def _builder(d):
	_assert_doctype(d.source_doctype)
	meta = frappe.get_meta(d.source_doctype)
	filters = _filters(d.filters_json)
	gb = (d.group_by or "").strip()
	if gb and not meta.get_field(gb):
		frappe.throw(_("{0} has no field {1}").format(d.source_doctype, gb))
	af = (d.aggregate_field or "").strip()
	if d.aggregate in ("Sum", "Average") and (not af or not meta.get_field(af) or meta.get_field(af).fieldtype not in NUMERIC):
		frappe.throw(_("{0} needs a numeric field.").format(_(d.aggregate)))
	rows = frappe.get_list(d.source_doctype, filters=filters, fields=["name"] + [x for x in {gb, af} if x], limit_page_length=20000)
	groups = {}
	for r in rows:
		k = r.get(gb) if gb else _("All")
		k = _("(not set)") if k in (None, "") else (_(k) if isinstance(k, str) else str(k))
		b = groups.setdefault(k, [0, 0.0])
		b[0] += 1
		b[1] += flt(r.get(af)) if af else 0
	series = []
	for k, (cnt, total) in groups.items():
		v = round(total, 2) if d.aggregate == "Sum" else round(total / cnt, 2) if d.aggregate == "Average" and cnt else cnt
		series.append((k, v))
	series.sort(key=lambda x: -x[1])
	cols = [c.strip() for c in (d.detail_columns or "").split(",") if c.strip()] or _default_columns(d.source_doctype)
	cols = [c for c in cols if c == "name" or meta.get_field(c)]
	detail = frappe.get_list(d.source_doctype, filters=filters, fields=cols, limit_page_length=200, order_by="modified desc")
	return {"labels": [s[0] for s in series], "series": [[s[1] for s in series]], "series_labels": [_(d.aggregate or "Count")],
		"columns": _labels(d.source_doctype, cols), "rows": detail, "total": len(rows), "route_doctype": d.source_doctype}


# ── built-ins ────────────────────────────────────────────────────────────────

def _bi_sama_maturity_by_domain():
	lines = frappe.get_list("GRC SAMA Assessment Line", filters={"applicable": 1}, fields=["domain", "current_level", "target_level"],
		limit_page_length=0, parent_doctype="GRC SAMA Assessment")
	by = {}
	for ln in lines:
		g = by.setdefault(ln.domain or "?", ([], []))
		g[0].append(cint(str(ln.current_level or "0")[:1]))
		g[1].append(cint(str(ln.target_level or "3")[:1]))
	labels = sorted(by)
	cur = [round(sum(by[k][0]) / len(by[k][0]), 2) for k in labels]
	tgt = [round(sum(by[k][1]) / len(by[k][1]), 2) for k in labels]
	rows = [{"domain": k, "current": c, "target": t, "gap": round(t - c, 2)} for k, c, t in zip(labels, cur, tgt)]
	return {"labels": labels, "series": [cur, tgt], "series_labels": [_("Current"), _("Target")], "rows": rows, "total": len(lines),
		"columns": [{"fieldname": "domain", "label": _("Domain")}, {"fieldname": "current", "label": _("Current")},
			{"fieldname": "target", "label": _("Target")}, {"fieldname": "gap", "label": _("Gap")}]}


def _bi_dsr_aging_by_type():
	rows = frappe.get_list("GRC Data Subject Request", fields=["name", "request_type", "received_on", "due_date", "status"], limit_page_length=0)
	today, by = getdate(), {}
	for r in rows:
		if r.received_on:
			by.setdefault(_(r.request_type or "(not set)"), []).append((today - getdate(r.received_on)).days)
	labels = sorted(by)
	overdue = [r for r in rows if r.due_date and getdate(r.due_date) < today and r.status not in ("Completed", "Rejected")]
	return {"labels": labels, "series": [[round(sum(by[k]) / len(by[k]), 1) for k in labels]], "series_labels": [_("Average days open")],
		"rows": overdue[:200], "total": len(rows), "route_doctype": "GRC Data Subject Request",
		"columns": _labels("GRC Data Subject Request", ["name", "request_type", "received_on", "due_date", "status"])}


def _bi_incidents_past_notification():
	rows = frappe.get_list("GRC Incident", filters={"regulator_notify_required": 1, "sdaia_notified_on": ("is", "not set")},
		fields=["name", "title", "severity", "status", "detected_on", "notify_deadline"], limit_page_length=500)
	now = now_datetime()
	late = [r for r in rows if r.notify_deadline and get_datetime(r.notify_deadline) < now]
	by = {}
	for r in late:
		by[_(r.severity or "?")] = by.get(_(r.severity or "?"), 0) + 1
	labels = sorted(by)
	return {"labels": labels, "series": [[by[k] for k in labels]], "series_labels": [_("Not notified")], "rows": late[:200],
		"total": len(late), "route_doctype": "GRC Incident",
		"columns": _labels("GRC Incident", ["name", "title", "severity", "status", "detected_on", "notify_deadline"])}


def _bi_policy_publication_pct():
	total = len(frappe.get_list("GRC Policy", pluck="name", limit_page_length=0))
	pub = len(frappe.get_list("GRC Policy", filters={"status": "Published"}, pluck="name", limit_page_length=0))
	pct = round(pub * 100.0 / total, 1) if total else 0
	rows = frappe.get_list("GRC Policy", filters={"status": ("not in", ("Published", "Retired"))},
		fields=["name", "title", "status", "policy_owner", "next_review_date"], limit_page_length=200)
	return {"labels": [_("Published")], "series": [[pct]], "series_labels": [_("% published")], "number": pct, "suffix": "%",
		"rows": rows, "total": total, "route_doctype": "GRC Policy",
		"columns": _labels("GRC Policy", ["name", "title", "status", "policy_owner", "next_review_date"])}


def _bi_risks_above_appetite():
	rows = frappe.get_list("GRC Risk", filters={"within_appetite": 0, "status": ("!=", "Closed"), "residual_score": (">", 0)},
		fields=["name", "title", "category", "residual_rating", "residual_score", "acceptance"], limit_page_length=0)
	rows = [r for r in rows if not r.acceptance]
	by = {}
	for r in rows:
		by[r.category or _("(not set)")] = by.get(r.category or _("(not set)"), 0) + 1
	labels = sorted(by, key=by.get, reverse=True)
	return {"labels": labels, "series": [[by[k] for k in labels]], "series_labels": [_("Above appetite")], "rows": rows[:200],
		"total": len(rows), "route_doctype": "GRC Risk",
		"columns": _labels("GRC Risk", ["name", "title", "category", "residual_rating", "residual_score"])}


def _bi_assets_unclassified():
	rows = frappe.get_list("GRC Asset", filters={"classification": ("is", "not set"), "status": ("!=", "Retired")},
		fields=["name", "asset_name", "asset_type", "asset_owner", "hosting"], limit_page_length=500)
	by = {}
	for r in rows:
		by[_(r.asset_type or "?")] = by.get(_(r.asset_type or "?"), 0) + 1
	labels = sorted(by, key=by.get, reverse=True)
	return {"labels": labels, "series": [[by[k] for k in labels]], "series_labels": [_("Unclassified")], "rows": rows[:200],
		"total": len(rows), "route_doctype": "GRC Asset",
		"columns": _labels("GRC Asset", ["name", "asset_name", "asset_type", "asset_owner", "hosting"])}


BUILTINS = {
	"sama_maturity_by_domain": _bi_sama_maturity_by_domain,
	"dsr_aging_by_type": _bi_dsr_aging_by_type,
	"incidents_past_sama_notification": _bi_incidents_past_notification,
	"policy_publication_pct": _bi_policy_publication_pct,
	"risks_above_appetite_by_category": _bi_risks_above_appetite,
	"assets_unclassified": _bi_assets_unclassified,
}


@frappe.whitelist()
def run_definition(name):
	_app_modules()
	d = frappe.get_doc("GRC Report Definition", name)
	d.check_permission("read")
	if d.definition_type == "Built-in":
		fn = BUILTINS.get(d.builtin_key)
		if not fn:
			frappe.throw(_("Unknown built-in report {0}").format(d.builtin_key))
		res = fn()
	else:
		res = _builder(d)
	res.update({"name": d.name, "title": _(d.report_title), "chart_type": d.chart_type or "Bar", "category": d.category or "General",
		"description": _(d.description or "")})
	return res


@frappe.whitelist()
def list_definitions():
	_app_modules()
	return frappe.get_list("GRC Report Definition", filters={"is_active": 1}, fields=["name", "report_title", "category", "chart_type",
		"definition_type", "source_doctype", "description"], order_by="category asc, report_title asc", limit_page_length=500)


@frappe.whitelist()
def create_definition(report_title, source_doctype, group_by="", aggregate="Count", aggregate_field="", chart_type="Bar",
		category="General", filters_json="", detail_columns="", description=""):
	frappe.only_for(EDITOR_ROLES)
	_assert_doctype(source_doctype)
	_filters(filters_json)
	doc = frappe.get_doc({"doctype": "GRC Report Definition", "report_title": (report_title or "").strip(), "definition_type": "Builder",
		"source_doctype": source_doctype, "group_by": (group_by or "").strip(), "aggregate": aggregate or "Count",
		"aggregate_field": (aggregate_field or "").strip(), "chart_type": chart_type or "Bar", "category": category or "General",
		"filters_json": (filters_json or "").strip(), "detail_columns": (detail_columns or "").strip(),
		"description": (description or "").strip(), "is_active": 1})
	if not doc.report_title:
		frappe.throw(_("Title is required."))
	_builder(doc)  # fail at save time, not on first view
	doc.insert()
	return doc.name


SEED = [
	{"report_title": "Maturity by Domain — Current vs Target", "definition_type": "Built-in", "builtin_key": "sama_maturity_by_domain",
		"category": "SAMA", "chart_type": "Bar", "description": "Average current and target maturity per SAMA domain, with the gap per domain."},
	{"report_title": "DSR Ageing by Request Type", "definition_type": "Built-in", "builtin_key": "dsr_aging_by_type", "category": "Privacy",
		"chart_type": "Bar", "description": "Average days open per data subject request type; the table lists overdue requests."},
	{"report_title": "Incidents Past Regulator Notification", "definition_type": "Built-in", "builtin_key": "incidents_past_sama_notification",
		"category": "Incidents", "chart_type": "Bar", "description": "Notifiable incidents whose regulator deadline passed with no notification recorded."},
	{"report_title": "Policy Publication %", "definition_type": "Built-in", "builtin_key": "policy_publication_pct", "category": "Policies",
		"chart_type": "Number", "description": "Share of policies published; the table lists everything still unpublished."},
	{"report_title": "Risks Above Appetite by Category", "definition_type": "Built-in", "builtin_key": "risks_above_appetite_by_category",
		"category": "Risk", "chart_type": "Donut", "description": "Open risks above appetite with no approved acceptance."},
	{"report_title": "Unclassified Assets by Type", "definition_type": "Built-in", "builtin_key": "assets_unclassified", "category": "Assets",
		"chart_type": "Donut", "description": "Active assets with no data classification, by asset type."},
	{"report_title": "Incidents by Severity", "definition_type": "Builder", "source_doctype": "GRC Incident", "group_by": "severity",
		"aggregate": "Count", "category": "Incidents", "chart_type": "Donut", "detail_columns": "name,title,severity,status,detected_on"},
	{"report_title": "Open Risks by Category", "definition_type": "Builder", "source_doctype": "GRC Risk", "group_by": "category",
		"aggregate": "Count", "filters_json": '[["status","!=","Closed"]]', "category": "Risk", "chart_type": "Bar",
		"detail_columns": "name,title,category,inherent_rating,residual_rating,status"},
	{"report_title": "Open Findings by Severity", "definition_type": "Builder", "source_doctype": "GRC Finding", "group_by": "severity",
		"aggregate": "Count", "filters_json": '[["status","not in",["Closed","Risk Accepted"]]]', "category": "Compliance",
		"chart_type": "Donut", "detail_columns": "name,title,severity,status,due_date"},
	{"report_title": "Third Parties by Risk Tier", "definition_type": "Builder", "source_doctype": "GRC Third Party", "group_by": "risk_tier",
		"aggregate": "Count", "filters_json": '[["status","!=","Offboarded"]]', "category": "Vendors", "chart_type": "Donut",
		"detail_columns": "name,party_name,criticality,risk_tier,next_assessment_due"},
	{"report_title": "SAMA Deliverables by Status", "definition_type": "Builder", "source_doctype": "GRC SAMA Deliverable",
		"group_by": "status", "aggregate": "Count", "category": "SAMA", "chart_type": "Donut"},
	{"report_title": "Project Plans — % Complete", "definition_type": "Builder", "source_doctype": "GRC Project Plan",
		"group_by": "plan_title", "aggregate": "Average", "aggregate_field": "pct_complete", "category": "Delivery", "chart_type": "Bar",
		"detail_columns": "name,plan_title,client,start_date,end_date,pct_complete,status"},
]


def seed():
	if not frappe.db.exists("DocType", "GRC Report Definition"):
		return
	for spec in SEED:
		if frappe.db.exists("GRC Report Definition", spec["report_title"]):
			continue
		if spec.get("source_doctype") and not frappe.db.exists("DocType", spec["source_doctype"]):
			continue
		try:
			frappe.get_doc(dict(spec, doctype="GRC Report Definition", is_active=1)).insert(ignore_permissions=True)
		except Exception:
			frappe.log_error(title=f"Report definition seed failed: {spec['report_title']}"[:140])
