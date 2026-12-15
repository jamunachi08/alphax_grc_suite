# Copyright (c) 2026, Neotec Integrated Solutions
"""Data for the desk dashboards: framework, consultant cockpit, Aramco CCC, audit calendar, project Gantt, KPIs and the
NCA template library. Every query goes through frappe.get_list (or checks read permission first), so a user only sees
records they could open in the desk."""

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, flt, getdate, nowdate

from alphax_grc_suite.utils.permissions import has_app_permission

from alphax_grc_suite.utils.scoring import OPEN_FINDING
STATUSES = ("Implemented", "Partially Implemented", "Not Implemented", "Not Applicable", "Not Assessed")


def _guard():
	if not has_app_permission():
		frappe.throw(_("Not permitted"), frappe.PermissionError)


# ── Framework dashboard ──────────────────────────────────────────────────────

@frappe.whitelist()
def framework_dashboard(framework=None, client=None):
	_guard()
	frameworks = frappe.get_list("GRC Framework", filters={"is_active": 1}, fields=["name", "title", "issuer"], order_by="title asc",
		limit_page_length=0)
	if not frameworks:
		return {"frameworks": []}
	framework = framework if framework in {f.name for f in frameworks} else frameworks[0].name
	fw = frappe.get_doc("GRC Framework", framework)

	reqs = frappe.get_list("GRC Requirement", filters={"framework": framework}, fields=["name", "ref_id", "title", "title_ar",
		"parent_requirement", "is_group", "level", "sequence"], order_by="sequence asc, ref_id asc", limit_page_length=0)
	by_name = {r.name: r for r in reqs}

	def root(name):
		seen = 0
		r = by_name.get(name)
		while r and r.parent_requirement and r.parent_requirement in by_name and seen < 12:
			r = by_name[r.parent_requirement]
			seen += 1
		return r

	a_filters = {"framework": framework, "status": ("!=", "Planned")}
	if client:
		a_filters["client"] = client
	assessments = frappe.get_list("GRC Assessment", filters=a_filters, fields=["name", "title", "status", "compliance_pct", "maturity_avg",
		"modified"], order_by="modified desc", limit_page_length=1)
	assessment = assessments[0] if assessments else None
	items = {}
	if assessment:
		for it in frappe.get_all("GRC Assessment Item", filters={"parent": assessment.name, "parenttype": "GRC Assessment"},
				fields=["requirement", "status", "maturity", "finding"]):
			items[it.requirement] = it

	mapped = set(frappe.get_all("GRC Control Mapping", filters={"framework": framework, "parenttype": "GRC Control"},
		pluck="requirement", distinct=True))

	domains, gaps = {}, []
	for r in reqs:
		if r.is_group:
			continue
		d = root(r.name) or r
		key = d.name
		g = domains.setdefault(key, {"name": key, "ref_id": d.ref_id, "title": d.title, "title_ar": d.title_ar,
			"total": 0, "mapped": 0, **{s: 0 for s in STATUSES}})
		g["total"] += 1
		g["mapped"] += 1 if r.name in mapped else 0
		it = items.get(r.name)
		st = it.status if it else "Not Assessed"
		g[st] = g.get(st, 0) + 1
		if st in ("Not Implemented", "Partially Implemented"):
			gaps.append({"requirement": r.name, "ref_id": r.ref_id, "title": r.title, "title_ar": r.title_ar, "status": st,
				"domain": d.ref_id or d.title, "finding": it.finding if it else None})
	for g in domains.values():
		applicable = g["total"] - g["Not Applicable"]
		g["compliance"] = round((g["Implemented"] + 0.5 * g["Partially Implemented"]) * 100.0 / applicable, 1) if applicable else 0
		g["coverage"] = round(g["mapped"] * 100.0 / g["total"], 1) if g["total"] else 0

	from alphax_grc_suite.api.cockpit import _readiness

	f_filters = {"framework": framework, "status": ("in", OPEN_FINDING)}
	sev = {}
	for f in frappe.get_list("GRC Finding", filters=f_filters, fields=["severity"], limit_page_length=0):
		sev[f.severity or "Medium"] = sev.get(f.severity or "Medium", 0) + 1
	leaves = [r for r in reqs if not r.is_group]
	totals = {s: sum(g[s] for g in domains.values()) for s in STATUSES}
	return {
		"frameworks": frameworks, "framework": framework, "title": fw.title, "issuer": fw.get("issuer"),
		"readiness": _readiness(framework), "assessment": assessment, "requirements": len(leaves), "totals": totals,
		"mapped": sum(1 for r in leaves if r.name in mapped), "domains": list(domains.values()),
		"gaps": gaps[:40], "gap_count": len(gaps), "findings": sev,
	}


# ── Consultant cockpit ───────────────────────────────────────────────────────

@frappe.whitelist()
def consultant_cockpit(consultant=None, include_closed=0):
	_guard()
	filters = {}
	if not cint(include_closed):
		filters["engagement_status"] = ("in", ("Draft", "Active", "On Hold"))
	if consultant:
		filters["lead_consultant"] = consultant
	rows = frappe.get_list("GRC Engagement", filters=filters, fields=["name", "engagement_title", "client", "engagement_type",
		"lead_consultant", "engagement_status", "current_phase_number", "current_phase_label", "phase_progress_pct",
		"days_in_current_phase", "is_overdue", "blocking_issues_count", "open_findings_count", "high_risks_count",
		"tasks_pending_count", "tasks_overdue_count", "evidence_rule_failures", "kickoff_date", "target_completion_date"],
		order_by="is_overdue desc, blocking_issues_count desc, modified desc", limit_page_length=200)
	today = getdate()
	for r in rows:
		score = 100 - 15 * cint(r.is_overdue) - 8 * cint(r.blocking_issues_count) - 5 * cint(r.tasks_overdue_count) \
			- 4 * cint(r.high_risks_count) - 2 * cint(r.evidence_rule_failures)
		r.health = max(0, min(100, score))
		r.health_band = "green" if r.health >= 75 else "orange" if r.health >= 50 else "red"
		r.days_left = date_diff(r.target_completion_date, today) if r.target_completion_date else None
	tasks = frappe.get_list("GRC Implementation Task", filters={"status": ("not in", ("Completed", "Cancelled")),
		"due_date": ("<", nowdate())}, fields=["name", "task_title", "engagement", "responsible_owner as assigned_to", "due_date", "status"],
		order_by="due_date asc", limit_page_length=30) if frappe.db.exists("DocType", "GRC Implementation Task") else []
	by_phase, by_type = {}, {}
	for r in rows:
		by_phase[r.current_phase_label or _("Not started")] = by_phase.get(r.current_phase_label or _("Not started"), 0) + 1
		by_type[r.engagement_type or "-"] = by_type.get(r.engagement_type or "-", 0) + 1
	return {"engagements": rows, "overdue_tasks": tasks, "by_phase": by_phase, "by_type": by_type,
		"summary": {"active": sum(1 for r in rows if r.engagement_status == "Active"), "overdue": sum(1 for r in rows if r.is_overdue),
			"blocked": sum(1 for r in rows if cint(r.blocking_issues_count)), "at_risk": sum(1 for r in rows if r.health < 50)}}


# ── Aramco CCC dashboard ─────────────────────────────────────────────────────

@frappe.whitelist()
def aramco_dashboard(client=None):
	_guard()
	cf = {"client": client} if client else {}
	engs = frappe.get_list("GRC Aramco CCC Engagement", filters=cf, fields=["name", "engagement_title", "client", "third_party_profile",
		"engagement_status", "service_class_tier", "compliance_percentage", "controls_assessed", "audit_scheduled_date",
		"audit_findings_open", "remediation_due_date", "linked_certificate", "lead_consultant"], order_by="modified desc",
		limit_page_length=200)
	certs = frappe.get_list("GRC Aramco Certificate", filters=cf, fields=["name", "certificate_number", "client", "third_party_profile",
		"status", "service_class_tier", "issue_date", "expiry_date", "renewal_status"], order_by="expiry_date asc", limit_page_length=200)
	today = getdate()
	for c in certs:
		c.days_to_expiry = date_diff(c.expiry_date, today) if c.expiry_date else None
	incidents = frappe.get_list("GRC Aramco Incident Notification", filters=dict(cf, notification_status=("!=", "Finalized")),
		fields=["name", "incident_title", "client", "third_party_profile", "notification_status", "reported_on", "next_update_due_on"],
		order_by="reported_on desc", limit_page_length=50)
	now = frappe.utils.now_datetime()
	for i in incidents:
		i.update_overdue = 1 if i.next_update_due_on and frappe.utils.get_datetime(i.next_update_due_on) < now else 0
	ctl = {}
	names = [e.name for e in engs]
	if names:
		for a in frappe.get_all("GRC Aramco Control Assessment", filters={"parent": ("in", names), "parenttype": "GRC Aramco CCC Engagement"},
				fields=["assessment_status"]):
			ctl[a.assessment_status or "Not Started"] = ctl.get(a.assessment_status or "Not Started", 0) + 1
	stages = {}
	for e in engs:
		stages[e.engagement_status or "-"] = stages.get(e.engagement_status or "-", 0) + 1
	return {"engagements": engs, "certificates": certs, "incidents": incidents, "control_status": ctl, "stages": stages,
		"summary": {"engagements": len(engs), "active_certs": sum(1 for c in certs if c.status in ("Active", "Expiring Soon")),
			"expiring_90": sum(1 for c in certs if c.days_to_expiry is not None and 0 <= c.days_to_expiry <= 90),
			"expired": sum(1 for c in certs if c.days_to_expiry is not None and c.days_to_expiry < 0),
			"open_incidents": len(incidents), "updates_overdue": sum(i.update_overdue for i in incidents)}}


# ── Annual audit calendar ────────────────────────────────────────────────────

@frappe.whitelist()
def audit_calendar(year=None):
	_guard()
	year = cint(year) or getdate().year
	start, end = f"{year}-01-01", f"{year}-12-31"
	events = []
	plans = frappe.get_list("GRC Audit Plan", pluck="name", limit_page_length=0)
	for p in frappe.get_all("GRC Audit Plan Item", filters={"parent": ("in", plans or [""]), "parenttype": "GRC Audit Plan",
			"plan_year_item": year, "item_status": ("!=", "Cancelled")}, fields=["name", "parent", "auditable_area",
			"auditable_entity", "audit_type", "planned_start", "planned_end", "item_status", "risk_rating", "engagement", "quarter",
			"lead_auditor"]):
		s = p.planned_start or _quarter_start(year, p.quarter)
		e = p.planned_end or (add_days(s, 30) if s else None)
		if s:
			events.append({"kind": "audit", "title": p.auditable_area or p.auditable_entity, "start": str(s), "end": str(e or s),
				"status": p.item_status, "rating": p.risk_rating, "route": ["Form", "GRC Audit Engagement", p.engagement] if p.engagement
				else ["Form", "GRC Audit Plan", p.parent], "who": p.lead_auditor, "type": p.audit_type})
	for g in frappe.get_list("GRC Audit Engagement", filters={"start_date": ("between", (start, end))}, fields=["name", "title",
			"start_date", "end_date", "status", "lead_auditor", "audit_plan"], limit_page_length=0):
		if g.audit_plan:
			continue
		events.append({"kind": "audit", "title": g.title, "start": str(g.start_date), "end": str(g.end_date or g.start_date),
			"status": g.status, "route": ["Form", "GRC Audit Engagement", g.name], "who": g.lead_auditor, "type": _("Ad hoc")})
	for o in frappe.get_list("GRC Recurring Obligation", filters={"active": 1, "next_due": ("between", (start, end))},
			fields=["name", "title", "next_due", "obligation_owner", "frequency"], limit_page_length=0) \
			if frappe.db.exists("DocType", "GRC Recurring Obligation") else []:
		events.append({"kind": "obligation", "title": o.title, "start": str(o.next_due), "end": str(o.next_due),
			"route": ["Form", "GRC Recurring Obligation", o.name], "who": o.obligation_owner, "type": o.frequency})
	for m in frappe.get_list("GRC Audit Committee Meeting", filters={"meeting_date": ("between", (start, end))},
			fields=["name", "title", "meeting_date", "meeting_type", "status"], limit_page_length=0) \
			if frappe.db.exists("DocType", "GRC Audit Committee Meeting") else []:
		events.append({"kind": "committee", "title": m.title or m.meeting_type, "start": str(m.meeting_date), "end": str(m.meeting_date),
			"status": m.status, "route": ["Form", "GRC Audit Committee Meeting", m.name], "type": m.meeting_type})
	return {"year": year, "events": events}


def _quarter_start(year, quarter):
	return {"Q1": f"{year}-01-01", "Q2": f"{year}-04-01", "Q3": f"{year}-07-01", "Q4": f"{year}-10-01"}.get(quarter)


@frappe.whitelist()
def roll_forward_plan(audit_plan, year=None):
	"""Copy the plan's recurring audits (not ad hoc, not cancelled) into a new draft plan for the next year."""
	src = frappe.get_doc("GRC Audit Plan", audit_plan)
	src.check_permission("read")
	frappe.has_permission("GRC Audit Plan", "create", throw=True)
	year = cint(year) or cint(src.get("plan_year") or getdate().year) + 1
	new = frappe.copy_doc(src)
	title = (src.title or src.name).replace(str(src.plan_year or ""), "").strip()
	new.update({"title": f"{title} {year}", "status": "Draft", "plan_year": year, "plan_version": 1,
		"committee_meeting": None, "committee_approved_on": None, "approved_by": None})
	new.set("items", [])
	new.set("changes", [])
	for it in src.get("items") or []:
		if it.is_ad_hoc or it.item_status in ("Cancelled", "Deferred"):
			continue
		row = it.as_dict(no_default_fields=True)
		row.pop("engagement", None)
		row.update({"plan_year_item": year, "item_status": "Planned",
			"planned_start": _shift(it.planned_start, year), "planned_end": _shift(it.planned_end, year)})
		new.append("items", row)
	new.flags.ignore_mandatory = True
	new.insert()
	return new.name


def _shift(d, year):
	if not d:
		return None
	d = getdate(d)
	try:
		return d.replace(year=year)
	except ValueError:
		return d.replace(year=year, day=28)


# ── Project Gantt ────────────────────────────────────────────────────────────

@frappe.whitelist()
def gantt(plan=None):
	_guard()
	plans = frappe.get_list("GRC Project Plan", filters={"status": ("not in", ("Cancelled",))}, fields=["name", "plan_title", "client",
		"status", "start_date", "end_date", "pct_complete"], order_by="modified desc", limit_page_length=100)
	if not plans:
		return {"plans": []}
	plan = plan if plan in {p.name for p in plans} else plans[0].name
	doc = frappe.get_doc("GRC Project Plan", plan)
	tasks = [{"name": t.name, "wbs": t.wbs, "title": t.task_title, "start": str(t.start_date) if t.start_date else None,
		"end": str(t.end_date) if t.end_date else None, "pct": flt(t.pct_complete), "status": t.status, "phase": t.phase,
		"milestone": cint(t.is_milestone), "depends_on": t.depends_on, "assigned_to": t.assigned_to, "idx": t.idx}
		for t in doc.tasks]
	return {"plans": plans, "plan": plan, "title": doc.plan_title, "start": str(doc.start_date) if doc.start_date else None,
		"end": str(doc.end_date) if doc.end_date else None, "pct": flt(doc.pct_complete), "spi": flt(doc.get("schedule_performance_index")),
		"cpi": flt(doc.get("cost_performance_index")), "tasks": tasks}


# ── KPI dashboard ────────────────────────────────────────────────────────────

@frappe.whitelist()
def kpi_dashboard(client=None, year=None):
	_guard()
	year = cint(year) or getdate().year
	f = {"client": client} if client else {}
	kpis = frappe.get_list("GRC KPI", filters=f, fields=["name", "kpi_id", "indicator_name", "indicator_name_ar", "cybersecurity_domain",
		"kpi_type", "frequency", "client"], order_by="kpi_id asc", limit_page_length=500)
	meas = {}
	if kpis:
		for m in frappe.get_all("GRC KPI Quarterly Measurement", filters={"parent": ("in", [k.name for k in kpis]),
				"parenttype": "GRC KPI", "year": year}, fields=["parent", "q1_target", "q1_actual", "q2_target", "q2_actual",
				"q3_target", "q3_actual", "q4_target", "q4_actual", "prior_year_q4_actual"]):
			meas[m.parent] = m
	out, on, off = [], 0, 0
	for k in kpis:
		m = meas.get(k.name)
		k.targets = [flt(m.get(f"q{i}_target")) if m else None for i in range(1, 5)]
		k.actuals = [flt(m.get(f"q{i}_actual")) if m and m.get(f"q{i}_actual") is not None else None for i in range(1, 5)]
		k.prior = flt(m.prior_year_q4_actual) if m else None
		last = next((i for i in range(3, -1, -1) if k.actuals[i] not in (None, 0) or (m and m.get(f"q{i + 1}_actual") == 0)), None)
		k.latest_q = (last + 1) if last is not None else None
		if last is not None and k.targets[last]:
			k.on_track = 1 if k.actuals[last] >= k.targets[last] else 0
			on += k.on_track
			off += 1 - k.on_track
		out.append(k)
	return {"year": year, "kpis": out, "summary": {"kpis": len(out), "measured": sum(1 for k in out if k.latest_q), "on_track": on,
		"off_track": off}}


# ── NCA template library ─────────────────────────────────────────────────────

@frappe.whitelist()
def nca_library(client=None):
	_guard()
	from alphax_grc_suite.consulting.nca_templates import LIBRARIES

	out = []
	adopted_policies = set(frappe.get_list("GRC Policy", filters={"client": client} if client else {"client": ("is", "not set")},
		pluck="title", limit_page_length=0))
	adopted_docs = set(frappe.get_list("GRC ISMS Document Register", filters={"client": client} if client else {"client": ("is", "not set")},
		pluck="document_title", limit_page_length=0)) if frappe.db.exists("DocType", "GRC ISMS Document Register") else set()
	for kind, dt in LIBRARIES.items():
		if not frappe.db.exists("DocType", dt):
			continue
		meta = frappe.get_meta(dt)
		fields = [f for f in ("name", "template_code", "template_name", "template_name_ar", "ecc_controls", "category", "kind",
			"applies_to", "word_url", "pdf_url") if f == "name" or meta.has_field(f)]
		for t in frappe.get_list(dt, fields=fields, order_by="template_code asc", limit_page_length=0):
			t.kind = kind
			t.adopted = 1 if t.template_name in (adopted_policies if kind in ("Policy", "Standard") else adopted_docs) else 0
			out.append(t)
	by_kind = {}
	for t in out:
		g = by_kind.setdefault(t.kind, {"total": 0, "adopted": 0})
		g["total"] += 1
		g["adopted"] += t.adopted
	return {"templates": out, "by_kind": by_kind, "client": client}
