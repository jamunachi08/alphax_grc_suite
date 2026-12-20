# Copyright (c) 2026, Neotec Integrated Solutions
"""GRC agents: scheduled workers that observe the GRC data, decide, and act within guardrails.

Guardrails
- every observation, decision and action is a step on a GRC Agent Run, and every action goes to the decision ledger
- low-risk steps (running a connector or check, reminding an owner, escalating) run when autonomy allows it
- record-creating steps (findings, actions) run only under "Act within limits"; otherwise they wait for approval
- an action limit per run stops the agent; a global pause in GRC Settings stops all agents
- approvals are decided by a GRC Manager or the agent's accountable person, and the stored action then runs once
"""

import json

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, getdate, now_datetime, nowdate

DUE_DAYS = {"Critical": 14, "High": 30, "Medium": 60, "Low": 90}
OPEN_FINDING = ("Open", "Action Planned", "In Remediation", "Pending Validation")


class Run:
	def __init__(self, agent, triggered_by):
		self.agent = agent
		self.doc = frappe.get_doc({"doctype": "GRC Agent Run", "agent": agent.name, "agent_type": agent.agent_type,
			"started_on": now_datetime(), "status": "Completed", "triggered_by": triggered_by})
		self.done = self.pending = self.obs = 0
		self.stopped = False

	def note(self, detail, doctype=None, name=None):
		self.obs += 1
		self._step("Observation", None, "Low", doctype, name, detail, "Done")

	def _step(self, kind, action, risk, doctype, name, detail, status, payload=None):
		self.doc.append("steps", {"seq": len(self.doc.steps) + 1, "kind": kind, "action": action, "risk": risk,
			"target_doctype": doctype, "target_name": name, "detail": (detail or "")[:1000], "status": status,
			"payload": json.dumps(payload, default=str) if payload else None})

	def act(self, action, risk, doctype, name, detail, payload):
		"""Run an action now if autonomy allows, otherwise queue it for approval."""
		if self.stopped:
			return
		if self.done >= cint(self.agent.max_actions or 20):
			self.stopped = True
			self._step("Skipped", action, risk, doctype, name, _("Action limit reached; remaining work waits for the next run."), "Skipped")
			return
		if _pending_exists(self.agent.name, action, doctype, name):
			return
		allowed = (risk == "Low" and self.agent.autonomy in ("Act on low-risk steps", "Act within limits")) or \
			(risk == "High" and self.agent.autonomy == "Act within limits")
		if not allowed:
			self.pending += 1
			self._step("Approval Needed", action, risk, doctype, name, detail, "Pending Approval", payload)
			return
		try:
			result = execute(action, payload, self.agent)
			self.done += 1
			self._step("Action", action, risk, result.get("doctype") or doctype, result.get("name") or name, detail, "Done", payload)
			_ledger("Agent Action", result.get("doctype") or doctype, result.get("name") or name, f"{self.agent.name}: {detail}")
		except Exception as e:
			self._step("Error", action, risk, doctype, name, f"{detail} — {str(e)[:300]}", "Failed", payload)

	def finish(self):
		d = self.doc
		d.finished_on = now_datetime()
		d.observations, d.actions_done, d.pending_approvals = self.obs, self.done, self.pending
		d.status = "Stopped at Limit" if self.stopped else "Approvals Pending" if self.pending else "Completed"
		d.summary = _("{0} observations, {1} actions taken, {2} waiting for approval").format(self.obs, self.done, self.pending)
		d.insert(ignore_permissions=True)
		self.agent.db_set({"last_run_on": now_datetime(), "last_status": d.status, "last_summary": d.summary}, update_modified=False)
		if self.pending and self.agent.accountable_user:
			_notify(self.agent.accountable_user, _("{0} needs your approval for {1} step(s)").format(self.agent.name, self.pending),
				"GRC Agent Run", d.name)
		return d


def _pending_exists(agent, action, doctype, name):
	return bool(frappe.db.sql("""select s.name from `tabGRC Agent Step` s join `tabGRC Agent Run` r on r.name = s.parent
		where r.agent = %s and s.action = %s and ifnull(s.target_doctype, '') = %s and ifnull(s.target_name, '') = %s
		and s.status = 'Pending Approval' limit 1""", (agent, action, doctype or "", name or "")))


def _ledger(event, doctype, name, summary):
	try:
		from alphax_grc_suite.utils.ledger import record

		record(event, doctype, name, None, None, summary[:1000])
	except Exception:
		frappe.log_error(title="Agent ledger entry failed")


def _notify(user, subject, doctype=None, name=None):
	if not user or not frappe.db.exists("User", user):
		return
	frappe.get_doc({"doctype": "Notification Log", "for_user": user, "subject": subject[:140], "type": "Alert",
		"document_type": doctype, "document_name": name, "email_content": subject}).insert(ignore_permissions=True)


def _remind(user, doctype, name, text, date=None):
	"""Notify the owner; add a to-do only when they have no open one for this record."""
	if not user:
		return False
	if not frappe.db.exists("ToDo", {"reference_type": doctype, "reference_name": name, "allocated_to": user, "status": "Open"}):
		frappe.get_doc({"doctype": "ToDo", "allocated_to": user, "reference_type": doctype, "reference_name": name,
			"description": text, "date": date, "priority": "High"}).insert(ignore_permissions=True)
	_notify(user, text, doctype, name)
	return True


# ── actions ──────────────────────────────────────────────────────────────────
def execute(action, payload, agent=None):
	p = payload or {}
	if action == "run_connector":
		from alphax_grc_suite.connectors.engine import run_connector

		res = run_connector(p["connector"], f"Agent {agent.name if agent else ''}".strip())
		return {"doctype": "GRC Connector Run", "name": res["run"]}
	if action == "run_check":
		from alphax_grc_suite.monitoring.runner import execute as run_check

		run = run_check(p["check"], triggered_by=f"Agent {agent.name if agent else ''}".strip())
		return {"doctype": "GRC Check Run", "name": run.name}
	if action == "remind":
		_remind(p["user"], p["doctype"], p["name"], p["text"], p.get("date"))
		return {"doctype": p["doctype"], "name": p["name"]}
	if action == "escalate":
		for u in p["users"]:
			_notify(u, p["text"], p["doctype"], p["name"])
		return {"doctype": p["doctype"], "name": p["name"]}
	if action == "create_finding":
		doc = frappe.get_doc(dict(p, doctype="GRC Finding")).insert(ignore_permissions=True)
		return {"doctype": "GRC Finding", "name": doc.name}
	if action == "create_action":
		doc = frappe.get_doc(dict(p, doctype="GRC Action")).insert(ignore_permissions=True)
		if p.get("reference_doctype") == "GRC Finding":
			frappe.db.set_value("GRC Finding", p["reference_name"], "status", "Action Planned")
		return {"doctype": "GRC Action", "name": doc.name}
	frappe.throw(_("Unknown agent action: {0}").format(action))


# ── behaviours ───────────────────────────────────────────────────────────────
def evidence_collector(run):
	since = add_days(now_datetime(), -1)
	for c in frappe.get_all("GRC Connector", filters={"enabled": 1}, fields=["name", "last_run_on", "last_status", "owner_user"]):
		if c.last_run_on and c.last_run_on > since and c.last_status == "Success":
			continue
		run.note(_("Connector {0} last ran {1} ({2})").format(c.name, c.last_run_on or _("never"), c.last_status or _("no result")), "GRC Connector", c.name)
		run.act("run_connector", "Low", "GRC Connector", c.name, _("Run connector {0} to refresh evidence").format(c.name), {"connector": c.name})
	soon = add_days(nowdate(), 30)
	for e in frappe.get_all("GRC Evidence", filters={"valid_until": ["between", [nowdate(), soon]], "status": ["!=", "Superseded"]},
			fields=["name", "title", "collected_by", "valid_until", "owner"], limit=200):
		who = e.collected_by if frappe.db.exists("User", e.collected_by or "") else e.owner
		run.act("remind", "Low", "GRC Evidence", e.name, _("Evidence {0} expires on {1}; ask {2} to renew it").format(e.title, e.valid_until, who),
			{"user": who, "doctype": "GRC Evidence", "name": e.name, "date": str(e.valid_until),
				"text": _("Evidence \"{0}\" expires on {1}. Please collect a fresh copy.").format(e.title, e.valid_until)})


def control_monitor(run):
	for chk in frappe.get_all("GRC Check", filters={"enabled": 1}, fields=["name", "title", "control", "auto_finding", "severity"]):
		runs = frappe.get_all("GRC Check Run", filters={"check": chk.name}, fields=["name", "status", "run_on", "violations"], order_by="run_on desc", limit=2)
		if not runs:
			continue
		last = runs[0]
		if last.status == "Fail":
			drifted = len(runs) > 1 and runs[1].status == "Pass"
			owner = frappe.db.get_value("GRC Control", chk.control, "control_owner") if chk.control else None
			if drifted:
				run.note(_("{0} changed from pass to fail ({1} violations)").format(chk.title, last.violations), "GRC Check", chk.name)
				if owner:
					run.act("remind", "Low", "GRC Check", chk.name, _("Tell the control owner that {0} started failing").format(chk.title),
						{"user": owner, "doctype": "GRC Check", "name": chk.name, "text": _("Control check \"{0}\" started failing: {1} violation(s).").format(chk.title, last.violations)})
			has_finding = frappe.db.exists("GRC Finding", {"source_doctype": "GRC Check", "source_name": chk.name, "status": ["in", OPEN_FINDING]})
			if not has_finding and not cint(chk.auto_finding):
				run.act("create_finding", "High", "GRC Check", chk.name, _("Raise a finding for the failing check {0}").format(chk.title),
					{"title": _("Failing control check: {0}").format(chk.title)[:140], "severity": chk.severity or "Medium", "source_type": "Automated Check",
						"source_doctype": "GRC Check", "source_name": chk.name, "control": chk.control, "finding_owner": owner,
						"condition": _("Check run {0} on {1} failed with {2} violation(s).").format(last.name, last.run_on, last.violations),
						"due_date": str(add_days(nowdate(), DUE_DAYS.get(chk.severity or "Medium", 60)))})
	stale = add_days(now_datetime(), -7)
	for chk in frappe.get_all("GRC Check", filters={"enabled": 1, "check_type": ["!=", "External"], "frequency": ["in", ["Daily", "Hourly", "Weekly"]]},
			fields=["name", "title"]):
		last = frappe.db.get_value("GRC Check Run", {"check": chk.name}, "run_on", order_by="run_on desc")
		if not last or last < stale:
			run.act("run_check", "Low", "GRC Check", chk.name, _("Run {0}; its last result is older than 7 days").format(chk.title), {"check": chk.name})


def owner_chaser(run):
	esc = cint(run.agent.escalate_after_days or 7)
	managers = [u for u in frappe.get_all("Has Role", filters={"role": "GRC Manager", "parenttype": "User"}, pluck="parent", distinct=True)
		if u not in ("Administrator",) and frappe.db.get_value("User", u, "enabled")]
	targets = [run.agent.accountable_user] + managers[:3]
	sources = [
		("GRC Action", "action_owner", "title", {"status": ["in", ["Open", "In Progress"]], "due_date": ["<", nowdate()]}),
		("GRC Finding", "finding_owner", "title", {"status": ["in", ["Open", "Action Planned"]], "due_date": ["<", nowdate()]}),
		("GRC Compliance Requirement", "requirement_owner", "title", {"stage": ["not in", ["Closed", "Closed - Not Applicable"]], "due_date": ["<", nowdate()]}),
	]
	for doctype, owner_field, title_field, flt in sources:
		for r in frappe.get_all(doctype, filters=flt, fields=["name", owner_field, title_field, "due_date"], limit=300):
			late = date_diff(nowdate(), r.due_date)
			who = r.get(owner_field)
			run.note(_("{0} {1} is {2} days overdue").format(_(doctype), r.name, late), doctype, r.name)
			if who:
				run.act("remind", "Low", doctype, r.name, _("Remind {0} about {1}").format(who, r.get(title_field)),
					{"user": who, "doctype": doctype, "name": r.name, "date": nowdate(),
						"text": _("\"{0}\" was due on {1} and is {2} days overdue.").format(r.get(title_field), r.due_date, late)})
			if late >= esc:
				run.act("escalate", "Low", doctype, r.name, _("Escalate {0}: {1} days overdue").format(r.name, late),
					{"users": [t for t in targets if t], "doctype": doctype, "name": r.name,
						"text": _("Escalation: \"{0}\" is {1} days overdue (owner {2}).").format(r.get(title_field), late, who or _("none"))})
	for m in frappe.get_all("GRC Compliance Monitoring Run", filters={"status": "Overdue"}, fields=["name", "requirement"], limit=100):
		owner = frappe.db.get_value("GRC Compliance Requirement", m.requirement, "requirement_owner")
		run.act("remind", "Low", "GRC Compliance Monitoring Run", m.name, _("Remind {0} about overdue monitoring {1}").format(owner, m.name),
			{"user": owner, "doctype": "GRC Compliance Monitoring Run", "name": m.name, "text": _("Monitoring run {0} is overdue.").format(m.name)})


def remediation_planner(run):
	findings = frappe.get_all("GRC Finding", filters={"status": "Open", "severity": ["in", ["Critical", "High"]]},
		fields=["name", "title", "severity", "finding_owner", "condition", "control", "recommendation"], limit=100)
	for f in findings:
		if frappe.db.exists("GRC Action", {"reference_doctype": "GRC Finding", "reference_name": f.name}):
			continue
		owner = f.finding_owner or run.agent.accountable_user
		plan = _draft_plan(f) if cint(run.agent.use_ai) else None
		desc = plan or f.recommendation or _("Fix the condition reported in finding {0}, then attach evidence that the control works.").format(f.name)
		run.act("create_action", "High", "GRC Finding", f.name, _("Plan remediation for {0} finding {1}").format(_(f.severity), f.title),
			{"title": _("Remediate: {0}").format(f.title)[:140], "action_type": "Corrective", "priority": f.severity, "status": "Open",
				"reference_doctype": "GRC Finding", "reference_name": f.name, "action_owner": owner,
				"due_date": str(add_days(nowdate(), DUE_DAYS[f.severity])), "description": desc})


def _draft_plan(finding):
	try:
		from alphax_grc_suite.utils.llm import chat

		text = chat([{"role": "system", "content": "You write short remediation plans for GRC findings: 3 to 5 numbered steps, each one sentence, ending with the evidence that proves the fix. No preamble."},
			{"role": "user", "content": json.dumps({"finding": finding.title, "condition": finding.condition, "control": finding.control}, default=str)}],
			json_mode=False, timeout=60)
		return ((text or "").strip() + "\n\n" + _("Drafted by an AI agent; review before acting.")) if text else None
	except Exception:
		return None


BEHAVIOURS = {"Evidence Collector": evidence_collector, "Control Monitor": control_monitor, "Owner Chaser": owner_chaser,
	"Remediation Planner": remediation_planner}


def run_agent(name, triggered_by="Manual"):
	if cint(frappe.db.get_single_value("GRC Settings", "agents_paused")):
		frappe.throw(_("All agents are paused in GRC Settings."))
	agent = frappe.get_doc("GRC Agent", name)
	run = Run(agent, triggered_by)
	try:
		BEHAVIOURS[agent.agent_type](run)
	except Exception as e:
		run._step("Error", None, "Low", None, None, str(e)[:500], "Failed")
		run.doc.status = "Failed"
		frappe.log_error(title=f"Agent {name} failed")
	return run.finish()


def decide(run_name, step_name, approve, note=None):
	run = frappe.get_doc("GRC Agent Run", run_name)
	agent = frappe.get_doc("GRC Agent", run.agent)
	roles = set(frappe.get_roles())
	if not (roles & {"GRC Manager", "System Manager"} or frappe.session.user == agent.accountable_user):
		frappe.throw(_("Only a GRC Manager or the agent's accountable person can decide."), frappe.PermissionError)
	step = next((s for s in run.steps if s.name == step_name), None)
	if not step or step.status != "Pending Approval":
		frappe.throw(_("This step is not waiting for approval."))
	step.decided_by, step.decided_on = frappe.session.user, now_datetime()
	if approve:
		try:
			res = execute(step.action, json.loads(step.payload or "{}"), agent)
			step.status = "Approved"
			step.target_doctype, step.target_name = res.get("doctype") or step.target_doctype, res.get("name") or step.target_name
			_ledger("Agent Approval", step.target_doctype, step.target_name, f"{agent.name}: {step.detail} (approved by {frappe.session.user})")
		except Exception as e:
			step.status = "Failed"
			step.detail = f"{step.detail} — {str(e)[:300]}"
	else:
		step.status = "Rejected"
		step.detail = f"{step.detail} — {_('Rejected')}: {note or ''}".strip()
		_ledger("Agent Rejection", step.target_doctype, step.target_name, f"{agent.name}: {step.detail}")
	run.pending_approvals = sum(1 for s in run.steps if s.status == "Pending Approval")
	if not run.pending_approvals and run.status == "Approvals Pending":
		run.status = "Completed"
	run.save(ignore_permissions=True)
	return step.status


def scheduled(frequency):
	if cint(frappe.db.get_single_value("GRC Settings", "agents_paused")):
		return
	for name in frappe.get_all("GRC Agent", filters={"enabled": 1, "schedule": frequency}, pluck="name"):
		try:
			run_agent(name, f"Schedule ({frequency})")
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title=f"Agent {name} failed")


def hourly():
	scheduled("Hourly")


def daily():
	scheduled("Daily")


def weekly():
	scheduled("Weekly")
