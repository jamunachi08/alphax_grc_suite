# Copyright (c) 2026, Neotec Integrated Solutions
"""Open regulatory requirements by age and lateness, with a stage chart."""

import frappe
from frappe import _
from frappe.utils import date_diff, getdate, nowdate

CLOSED = ("Closed", "Closed - Not Applicable")


def bucket(days):
	if days <= 30:
		return _("0-30 days")
	if days <= 60:
		return _("31-60 days")
	if days <= 90:
		return _("61-90 days")
	return _("Over 90 days")


def execute(filters=None):
	f = frappe._dict(filters or {})
	cond = {} if f.get("include_closed") else {"stage": ["not in", list(CLOSED)]}
	for k in ("regulator", "requirement_owner", "risk_rating"):
		if f.get(k):
			cond[k] = f.get(k)
	today = getdate(nowdate())
	rows = []
	for r in frappe.get_list("GRC Compliance Requirement", filters=cond, fields=["name", "title", "regulator", "stage", "risk_rating",
			"requirement_owner", "due_date", "creation", "reopen_count"], order_by="due_date asc", limit_page_length=0):
		age = date_diff(today, getdate(r.creation))
		late = max(date_diff(today, r.due_date), 0) if r.due_date and r.stage not in CLOSED else 0
		rows.append(frappe._dict(r, age=age, overdue_days=late, bucket=bucket(age)))
	cols = [
		{"fieldname": "name", "label": _("Requirement"), "fieldtype": "Link", "options": "GRC Compliance Requirement", "width": 130},
		{"fieldname": "title", "label": _("Title"), "fieldtype": "Data", "width": 240},
		{"fieldname": "regulator", "label": _("Regulator"), "fieldtype": "Link", "options": "GRC Regulator", "width": 90},
		{"fieldname": "stage", "label": _("Stage"), "fieldtype": "Data", "width": 100},
		{"fieldname": "risk_rating", "label": _("Risk"), "fieldtype": "Data", "width": 80},
		{"fieldname": "requirement_owner", "label": _("Owner"), "fieldtype": "Link", "options": "User", "width": 150},
		{"fieldname": "due_date", "label": _("Due"), "fieldtype": "Date", "width": 100},
		{"fieldname": "age", "label": _("Days open"), "fieldtype": "Int", "width": 90},
		{"fieldname": "bucket", "label": _("Age band"), "fieldtype": "Data", "width": 100},
		{"fieldname": "overdue_days", "label": _("Days overdue"), "fieldtype": "Int", "width": 100},
		{"fieldname": "reopen_count", "label": _("Reopened"), "fieldtype": "Int", "width": 80},
	]
	stages = ["Received", "Assessment", "Design", "Delivery", "Validation", "Approval", "Released", "Monitoring", "Reopened"]
	chart = {"data": {"labels": [_(s) for s in stages], "datasets": [{"name": _("Requirements"), "values": [sum(1 for r in rows if r.stage == s) for s in stages]}]},
		"type": "bar", "colors": ["#4A7DC4"]}
	late = sum(1 for r in rows if r["overdue_days"])
	summary = [{"label": _("Open requirements"), "value": sum(1 for r in rows if r.stage not in CLOSED), "indicator": "blue"},
		{"label": _("Overdue"), "value": late, "indicator": "red" if late else "green"}]
	return cols, rows, None, chart, summary
