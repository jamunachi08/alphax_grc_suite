# Copyright (c) 2026, Neotec Integrated Solutions
"""Load and remove sector demo packs.

Every record a pack creates is listed on its GRC Demo Dataset, and every shared record it changes (library controls,
threats) is listed with its original values, so removing a pack deletes exactly what it made and puts shared records
back as they were. Each pack loads inside a savepoint: if anything fails, nothing from that pack stays."""

import json
import zlib

import frappe
from frappe import _
from frappe.utils import add_days, add_months, add_to_date, now_datetime, nowdate

from alphax_grc_suite.setup.sector_demo_data import PACKS

MANAGERS = ("System Manager", "GRC Manager")


class Pack:
	def __init__(self, key):
		self.key, self.p = key, PACKS[key]
		self.user = frappe.session.user
		self.records = []
		self.client = self.p["client"]["client_code"]

	# ── tracking ────────────────────────────────────────────────────────────────
	def new(self, doc, **flags):
		d = frappe.get_doc(doc)
		d.flags.ignore_permissions = True
		for k, v in flags.items():
			setattr(d.flags, k, v)
		d.insert()
		self.records.append({"ref_doctype": d.doctype, "ref_name": d.name, "action": "Created"})
		return d

	def modify(self, doctype, name, values):
		if not frappe.db.exists(doctype, name):
			return
		before = frappe.db.get_value(doctype, name, list(values), as_dict=True)
		shared = frappe.db.exists("GRC Demo Record", {"parenttype": "GRC Demo Dataset", "ref_doctype": doctype, "ref_name": name,
			"action": "Modified"})
		if not shared and not any(str(before.get(k) or "") != str(v or "") for k, v in values.items()):
			return
		self.records.append({"ref_doctype": doctype, "ref_name": name, "action": "Modified", "original": json.dumps(before, default=str)})
		frappe.db.set_value(doctype, name, values, update_modified=False)

	def add_child(self, parent_doctype, parent, table, child_doctype, row):
		doc = frappe.get_doc(parent_doctype, parent)
		key = next(iter(row))
		existing = next((r for r in doc.get(table) if r.get(key) == row[key]), None)
		if existing:
			# only claim it if another demo pack added it (a row the user added is never touched)
			if frappe.db.exists("GRC Demo Record", {"parenttype": "GRC Demo Dataset", "ref_name": existing.name, "action": "Child Row"}):
				self.records.append({"ref_doctype": child_doctype, "ref_name": existing.name, "action": "Child Row", "parent_doctype": parent_doctype,
					"original": json.dumps({"parent": parent, "shared": 1})})
			return
		ch = doc.append(table, row)
		doc.flags.ignore_permissions = True
		doc.save()
		self.records.append({"ref_doctype": child_doctype, "ref_name": ch.name, "action": "Child Row", "parent_doctype": parent_doctype,
			"original": json.dumps({"parent": parent})})

	# ── helpers ─────────────────────────────────────────────────────────────────
	@staticmethod
	def pick(seed, n):
		return zlib.crc32(f"{seed}".encode()) % n

	def exists(self, doctype, name):
		return bool(name) and frappe.db.exists(doctype, name)

	# ── build ───────────────────────────────────────────────────────────────────
	def build(self):
		p, u, c = self.p, self.user, self.client
		today = nowdate()
		self.new(dict(p["client"], doctype="GRC Client Profile", country="Saudi Arabia", is_active=1, lead_consultant=u,
			engagement_start=add_months(today, -6), primary_contact="Demo contact", contact_email="demo@example.com"))

		for issue, ar, typ, cat, effect in p.get("context", []):
			self.new({"doctype": "GRC Context Issue", "issue": issue, "issue_ar": ar, "issue_type": typ, "category": cat, "client": c,
				"owner_user": u, "effect": effect, "next_review": add_months(today, 6)})
		for party, ar, typ, rel, needs in p.get("parties", []):
			self.new({"doctype": "GRC Interested Party", "party": party, "party_ar": ar, "party_type": typ, "relevance": rel, "needs": needs,
				"client": c, "owner_user": u, "legal_requirement": 1 if typ == "Regulator" else 0})
		for obj, ar, measure, target, prog, status, months in p.get("objectives", []):
			self.new({"doctype": "GRC Security Objective", "objective": obj, "objective_ar": ar, "measure": measure, "target_value": target,
				"progress": prog, "status": status, "target_date": add_months(today, months), "objective_owner": u, "client": c})

		for code, name, typ, cls, host, ci, ii, ai, pii, crit in p.get("assets", []):
			self.new({"doctype": "GRC Asset", "asset_code": code, "asset_name": name, "asset_type": typ, "classification": cls, "hosting": host,
				"confidentiality": ci, "integrity": ii, "availability": ai, "contains_personal_data": pii, "criticality": crit,
				"asset_owner": u, "status": "Active", "notes": f"{p['label']} demo"})

		# library controls used by this pack are shown as implemented (restored on removal)
		used = sorted({x for r in p.get("risks", []) for x in r[7]} | {x for pol in p.get("policies", []) for x in pol[4]} | set(p.get("mitigations", {})))
		for i, code in enumerate(used):
			if self.exists("GRC Control", code):
				eff = ("Effective", "Partially Effective", "Effective")[self.pick(self.key + code, 3)]
				self.modify("GRC Control", code, {"status": "Operating" if i % 3 else "Implemented", "design_effectiveness": "Effective",
					"operating_effectiveness": eff, "control_owner": frappe.db.get_value("GRC Control", code, "control_owner") or u})

		risks = []
		for title, ar, cat, lik, imp, assets, threats, controls, treat in p.get("risks", []):
			r = self.new({"doctype": "GRC Risk", "title": title, "title_ar": ar, "category": cat, "client": c, "risk_owner": u,
				"status": "In Treatment" if treat == "Mitigate" else "Assessed", "inherent_likelihood": lik, "inherent_impact": imp,
				"treatment": treat, "assets": [{"asset": a} for a in assets if self.exists("GRC Asset", a)],
				"threats": [{"threat": t} for t in threats if self.exists("GRC Threat", t)],
				"controls": [{"control": x} for x in controls if self.exists("GRC Control", x)],
				"next_review_date": add_months(today, 3 if imp in ("Severe", "Major") else 6)})
			risks.append(r.name)

		for name, ri, unit, direction, target, amber, red, readings in p.get("kris", []):
			self.new({"doctype": "GRC KRI", "kri_name": f"{name} ({p['prefix']})", "indicator_type": "KRI", "risk": risks[ri] if ri < len(risks) else None,
				"kri_owner": u, "unit": unit, "direction": direction, "target_value": target, "amber_threshold": amber, "red_threshold": red,
				"frequency": "Monthly", "readings": [{"reading_date": add_months(today, k - len(readings) + 1), "value": v} for k, v in enumerate(readings)]})

		assessment = None
		if p.get("assessment") and self.exists("GRC Framework", p["assessment"][0]):
			fw, impl, part, na, title = p["assessment"]
			a = self.new({"doctype": "GRC Assessment", "title": f"{title} · {p['client']['client_name']}", "framework": fw, "client": c,
				"assessment_type": "Self-Assessment", "status": "In Progress", "lead_assessor": u, "start_date": add_months(today, -2),
				"end_date": add_months(today, 1)})
			a.load_requirements(prefill=0)
			a.reload()
			self.answer(a, impl, part, na)
			assessment = a.name

		if p.get("campaign") and p.get("entities"):
			title, fw = p["campaign"]
			targets = []
			for name, typ in p["entities"]:
				e = self.new({"doctype": "GRC Auditable Entity", "entity_name": name, "entity_type": typ})
				targets.append({"target_type": "Auditable Entity", "target": e.name, "lead_assessor": u})
			camp = self.new({"doctype": "GRC Assessment Campaign", "title": f"{title} (Demo)", "framework": fw, "campaign_owner": u,
				"start_date": add_months(today, -1), "due_date": add_months(today, 2), "targets": targets})
			camp.launch()
			camp.reload()
			for k, t in enumerate(camp.targets):
				self.records.append({"ref_doctype": "GRC Assessment", "ref_name": t.assessment, "action": "Created"})
				ta = frappe.get_doc("GRC Assessment", t.assessment)
				self.answer(ta, 45 + 12 * k, 25, 4, seed=k)
			camp.rollup()

		if assessment and p.get("journey") and self.exists("GRC Journey Template", p["journey"]):
			j = frappe.get_doc({"doctype": "GRC Journey", "title": f"{p['journey']} · {p['client']['client_name']}", "template": p["journey"],
				"client": c, "journey_owner": u, "assessment": assessment})
			j.flags.ignore_permissions = True
			j.insert()
			self.records.append({"ref_doctype": "GRC Journey", "ref_name": j.name, "action": "Created"})
			done = max(2, len(j.steps) // 3)
			for s in j.steps[:done]:
				s.status = "Done"
			if len(j.steps) > done:
				j.steps[done].status = "In Progress"
			j.save()

		tps = []
		for name, services, crit, data, sysacc, host, dpa, audit, fourth in p.get("third_parties", []):
			t = self.new({"doctype": "GRC Third Party", "party_name": name, "client": c, "services": services, "criticality": crit,
				"data_access": data, "system_access": sysacc, "hosting_location": host, "has_dpa": dpa, "has_nda": 1, "right_to_audit": audit,
				"status": "Active", "relationship_owner": u, "country": "Saudi Arabia" if host == "In Kingdom" else None,
				"last_assessed_on": add_months(today, -8) if crit != "Critical" or dpa else None,
				"next_assessment_due": add_months(today, 4 if dpa else -1),
				"fourth_parties": [{"party_name": f[0], "service": f[1], "hosting_location": f[2], "critical": f[3], "approved": 1 - f[3]} for f in fourth]})
			tps.append(t.name)
		for title, ti, outs, material, crit, months, notice, value, loc, notified, exitp in p.get("contracts", []):
			self.new({"doctype": "GRC Third Party Contract", "contract_title": f"{title} ({p['prefix']})", "third_party": tps[ti],
				"contract_owner": u, "start_date": add_months(today, -18), "end_date": add_months(today, months), "notice_days": notice,
				"annual_value": value, "is_outsourcing": outs, "is_material": material, "service_criticality": crit, "data_location": loc,
				"regulator_notified_on": add_months(today, -17) if notified else None, "exit_plan": exitp, "has_sla": 1,
				"right_to_audit": frappe.db.get_value("GRC Third Party", tps[ti], "right_to_audit"), "security_clauses": 1})

		for title, asset, sev, cvss, cve, source, ago in p.get("vulns", []):
			self.new({"doctype": "GRC Vulnerability", "title": title, "asset": asset, "severity": sev, "cvss_score": cvss, "cve_id": cve,
				"source": source, "status": "In Remediation" if ago > 30 else "Open", "discovered_on": add_days(today, -ago),
				"risk": risks[0] if risks else None})

		for title, typ, sev, ago, status, personal, recs in p.get("incidents", []):
			self.new({"doctype": "GRC Incident", "title": title, "client": c, "incident_type": typ, "severity": sev, "status": status,
				"detected_on": add_to_date(now_datetime(), days=-ago), "incident_lead": u, "reported_by": u, "personal_data_involved": personal,
				"records_affected": recs, "description": f"{p['label']} demo incident.",
				"contained_on": add_days(today, -ago + 1) if status not in ("Reported", "Triaged") else None,
				"closed_on": add_days(today, -ago + 6) if status == "Closed" else None,
				"root_cause": "Demo" if status == "Closed" else None, "lessons_learned": "Demo" if status == "Closed" else None})

		eng = None
		if p.get("engagement"):
			title, typ, fw, status, scope = p["engagement"]
			eng = self.new({"doctype": "GRC Audit Engagement", "title": title, "client": c, "audit_type": typ,
				"framework": fw if self.exists("GRC Framework", fw) else None, "status": "Planning", "lead_auditor": u,
				"start_date": add_months(today, -1), "end_date": add_months(today, 1), "scope": scope,
				"objectives": "Assess design and operation of the key controls in scope."}).name
			if status != "Planning":
				frappe.db.set_value("GRC Audit Engagement", eng, "status", status, update_modified=False)

		for k, (title, sev, src, fw, cond, rec, actions) in enumerate(p.get("findings", [])):
			f = self.new({"doctype": "GRC Finding", "title": title, "client": c, "severity": sev, "source_type": src,
				"framework": fw if self.exists("GRC Framework", fw) else None, "status": "Action Planned", "finding_owner": u,
				"due_date": add_days(today, (-10 if k == 0 else 45)), "condition": cond, "recommendation": rec,
				"engagement": eng if src == "Audit" else None, "risk": risks[k] if k < len(risks) else None})
			for n, at in enumerate(actions):
				self.new({"doctype": "GRC Action", "title": at, "client": c, "reference_doctype": "GRC Finding", "reference_name": f.name,
					"action_type": "Corrective", "status": "In Progress" if n == 0 else "Open", "priority": "High" if sev in ("Critical", "High") else "Medium",
					"action_owner": u, "due_date": add_days(today, -5 if (k == 0 and n == 0) else 30 + 15 * n)})

		pas = []
		for act, ar, purpose, basis, cats, sensitive, large, cross, dpia in p.get("processing", []):
			pa = self.new({"doctype": "GRC Processing Activity", "activity_name": f"{act} ({p['prefix']})", "activity_name_ar": ar, "role": "Controller",
				"activity_owner": u, "status": "Active", "purpose": purpose, "legal_basis": basis, "data_categories": cats, "sensitive_data": sensitive,
				"large_scale": large, "cross_border": cross, "transfer_mechanism": "Standard Contractual Clauses" if cross else "Not Applicable",
				"transfer_countries": "Outside the Kingdom" if cross else None, "dpia_required": dpia, "dpia_status": "In Progress" if dpia else "Not Required",
				"retention": "As per retention schedule", "last_reviewed_on": add_months(today, -4)})
			pas.append(pa.name)
			if dpia:
				self.new({"doctype": "GRC DPIA", "title": f"DPIA · {act}", "processing_activity": pa.name, "status": "In Review", "assessor": u,
					"necessity": purpose, "likelihood": "Possible", "impact": "Major", "risks": "Unauthorised access, excessive retention.",
					"mitigations": "Role-based access, encryption, retention schedule."})
		for k, (who, typ, ago) in enumerate(p.get("dsr", [])):
			self.new({"doctype": "GRC Data Subject Request", "requester_name": who, "request_type": typ, "received_on": add_days(today, -ago),
				"status": "In Progress" if ago < 30 else "Completed", "assigned_to": u, "identity_verified": 1,
				"processing_activity": pas[k % len(pas)] if pas else None, "completed_on": add_days(today, -ago + 20) if ago >= 30 else None,
				"response_summary": "Request fulfilled and the requester informed." if ago >= 30 else None})

		for code, title, ar, cat, controls in p.get("policies", []):
			self.new({"doctype": "GRC Policy", "policy_code": code, "title": title, "title_ar": ar, "client": c, "document_type": "Policy",
				"policy_category": cat if self.exists("GRC Policy Category", cat) else None, "status": "Published", "version": "1.0",
				"policy_owner": u, "approver": u, "approved_by": u, "approved_on": add_months(today, -10), "effective_date": add_months(today, -10),
				"review_months": 12, "next_review_date": add_months(today, 2 if code.endswith(("ACC", "CHG", "RAV")) else -1),
				"content": f"<p>{title} for {p['client']['client_name']}. Demo content.</p>",
				"controls": [{"control": x} for x in controls if self.exists("GRC Control", x)]})

		for proc, ar, crit, mtpd, rto, rpo, assets, loss in p.get("bia", []):
			self.new({"doctype": "GRC Business Impact Analysis", "process_name": f"{proc} ({p['prefix']})", "process_name_ar": ar, "process_owner": u,
				"status": "Draft", "criticality": crit, "mtpd_hours": mtpd, "rto_hours": rto, "rpo_hours": rpo, "loss_per_day": loss,
				"impact_4h": "Moderate", "impact_24h": "Major", "impact_72h": "Severe", "impact_1w": "Severe", "next_review": add_months(today, 12),
				"dependencies": [{"asset": a, "dependency_type": "Application"} for a in assets if self.exists("GRC Asset", a)]})

		if p.get("raci"):
			title, ar, acts = p["raci"]
			self.new({"doctype": "GRC Responsibility Matrix", "title": f"{title} ({p['prefix']})", "title_ar": ar, "client": c, "status": "Approved",
				"activities": [{"activity": a, "activity_ar": aa, "responsible": r, "accountable": acc, "consulted": cc, "informed": ii}
					for a, aa, r, acc, cc, ii in acts]})

		for threat, techs in p.get("attack", {}).items():
			for t in techs:
				if self.exists("GRC Threat", threat) and self.exists("GRC ATTACK Technique", t):
					self.add_child("GRC Threat", threat, "attack_techniques", "GRC Threat Technique", {"technique": t})
		for control, mits in p.get("mitigations", {}).items():
			for m in mits:
				if self.exists("GRC Control", control) and self.exists("GRC ATTACK Mitigation", m):
					self.add_child("GRC Control", control, "attack_mitigations", "GRC Control ATTACK Mitigation", {"mitigation": m})

	def answer(self, a, impl, part, na, seed=0):
		"""Fill an assessment deterministically: impl% implemented, part% partial, na% not applicable, the rest not implemented,
		leaving the last 8% unanswered so the work in progress shows."""
		for it in a.items:
			roll = self.pick(f"{self.key}{seed}{it.requirement}", 100)
			if roll >= 92:
				continue
			roll = roll * 100 // 92
			if roll < impl:
				it.status = "Implemented"
			elif roll < impl + part:
				it.status, it.justification = "Partially Implemented", "Partly in place; remediation planned."
			elif roll < impl + part + na:
				it.status, it.justification = "Not Applicable", "Out of scope for this organisation."
			else:
				it.status, it.justification = "Not Implemented", "Gap confirmed during the assessment."
		for k, it in enumerate(a.items[:12]):
			it.assigned_to, it.answer_due = self.user, add_days(nowdate(), -3 if k < 3 else 10)
		a.flags.ignore_permissions = True
		a.save()


# ── API ──────────────────────────────────────────────────────────────────────
def _summary(records):
	counts = {}
	for r in records:
		if r["action"] == "Created":
			counts[r["ref_doctype"]] = counts.get(r["ref_doctype"], 0) + 1
	return ", ".join(f"{v} {k.replace('GRC ', '')}" for k, v in sorted(counts.items(), key=lambda x: -x[1]))


def load_pack(key):
	if key not in PACKS:
		frappe.throw(_("Unknown demo pack {0}").format(key))
	if frappe.db.exists("GRC Demo Dataset", key):
		return {"pack": key, "status": "exists"}
	pack = Pack(key)
	if frappe.db.exists("GRC Client Profile", pack.client):
		frappe.throw(_("Client {0} already exists. Remove it before loading the {1} demo.").format(pack.client, _(PACKS[key]["label"])))
	frappe.db.savepoint("axg_demo_pack")
	try:
		pack.build()
	except Exception:
		frappe.db.rollback(save_point="axg_demo_pack")
		frappe.log_error(title=f"GRC demo pack failed: {key}")
		raise
	created = sum(1 for r in pack.records if r["action"] == "Created")
	ds = frappe.get_doc({"doctype": "GRC Demo Dataset", "pack": key, "pack_label": PACKS[key]["label"], "client": pack.client,
		"status": "Loaded", "loaded_on": now_datetime(), "loaded_by": frappe.session.user, "record_count": created,
		"summary": _summary(pack.records), "records": pack.records})
	ds.flags.ignore_permissions = True
	ds.insert()
	return {"pack": key, "status": "loaded", "records": created, "client": pack.client}


def remove_pack(key):
	if not frappe.db.exists("GRC Demo Dataset", key):
		return {"pack": key, "status": "absent"}
	ds = frappe.get_doc("GRC Demo Dataset", key)
	rows = list(reversed(ds.records))
	failed = []
	frappe.flags.in_demo_removal = True
	try:
		for r in rows:
			others = frappe.get_all("GRC Demo Record", filters={"parenttype": "GRC Demo Dataset", "parent": ("!=", key),
				"ref_doctype": r.ref_doctype, "ref_name": r.ref_name, "action": r.action}, fields=["name", "parent", "original"])
			if r.action == "Child Row":
				if not others:
					frappe.db.delete(r.ref_doctype, {"name": r.ref_name})
			elif r.action == "Modified":
				if not others:
					frappe.db.set_value(r.ref_doctype, r.ref_name, json.loads(r.original or "{}"), update_modified=False)
				else:
					# another pack still changes this record: hand over the true original if ours is the older one
					loaded = {d.name: d.loaded_on for d in frappe.get_all("GRC Demo Dataset", fields=["name", "loaded_on"])}
					first = min(others, key=lambda o: loaded.get(o.parent) or now_datetime())
					if (ds.loaded_on or now_datetime()) <= (loaded.get(first.parent) or now_datetime()):
						frappe.db.set_value("GRC Demo Record", first.name, "original", r.original, update_modified=False)
		# children first (DocType dependency order inside reversed list), retry once for link order
		pending = [r for r in rows if r.action == "Created"]
		for _attempt in range(3):
			left = []
			for r in pending:
				if not frappe.db.exists(r.ref_doctype, r.ref_name):
					continue
				try:
					frappe.delete_doc(r.ref_doctype, r.ref_name, force=True, ignore_permissions=True, delete_permanently=True)
				except Exception:
					left.append(r)
			pending = left
			if not pending:
				break
		failed = [f"{r.ref_doctype} {r.ref_name}" for r in pending]
	finally:
		frappe.flags.in_demo_removal = False
	# refresh ATT&CK mitigation lists for controls the pack touched
	for r in rows:
		if r.action == "Child Row" and r.parent_doctype == "GRC Control":
			from alphax_grc_suite.api.threat_intel import update_mitigation_controls

			parent = json.loads(r.original or "{}").get("parent")
			if parent and frappe.db.exists("GRC Control", parent):
				update_mitigation_controls(frappe.get_doc("GRC Control", parent))
	if failed:
		frappe.log_error(title=f"GRC demo pack removal left records: {key}", message="\n".join(failed))
	frappe.delete_doc("GRC Demo Dataset", key, force=True, ignore_permissions=True)
	return {"pack": key, "status": "removed", "left": failed}


@frappe.whitelist()
def packs():
	frappe.only_for(MANAGERS)
	loaded = {d.name: d for d in frappe.get_all("GRC Demo Dataset", fields=["name", "record_count", "loaded_on", "client"])}
	ar = (frappe.local.lang or "").startswith("ar")
	return [{"key": k, "label": (ar and v["label_ar"]) or _(v["label"]), "organisation": (ar and v["client"]["client_name_ar"]) or v["client"]["client_name"],
		"loaded": k in loaded, "records": loaded[k].record_count if k in loaded else 0} for k, v in PACKS.items()]


@frappe.whitelist()
def load(packs):
	frappe.only_for(MANAGERS)
	keys = json.loads(packs) if isinstance(packs, str) else packs
	out = []
	for k in keys:
		out.append(load_pack(k))
		frappe.db.commit()
	return out


@frappe.whitelist()
def remove(packs):
	frappe.only_for(MANAGERS)
	keys = json.loads(packs) if isinstance(packs, str) else packs
	out = []
	for k in keys:
		out.append(remove_pack(k))
		frappe.db.commit()
	return out
