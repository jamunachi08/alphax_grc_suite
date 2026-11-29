"""Evidence ingest API.

Accepts the open "connector finding" JSON contract (one document per evaluated resource):
	{"schema_version": "1.0.0", "source": "aws-inspector", "source_version": "1.2.3", "run_id": "...",
	 "collected_at": "...", "resource": {"type": "...", "id": "..."},
	 "evaluations": [{"control_framework": "SCF", "control_id": "IAC-06", "status": "fail",
	                  "severity": "high", "message": "..."}]}

POST /api/method/alphax_grc_suite.api.ingest.findings  (token auth; GRC Integration role)
Body: one document, or {"documents": [...]}.

Each evaluation is resolved to AlphaX controls (explicit mapping → framework reference → family prefix).
Results are grouped per (collector, control) into an External GRC Check, so they flow through the
same pipeline as built-in checks: check runs, findings, evidence, exceptions, KRIs and the ledger.
"""

import hashlib
import json
import time

import frappe
from frappe import _

FW_ALIASES = {
	"ISO-27001-2022": ("iso27001", "iso-27001", "iso27001:2022", "iso-27001-2022", "iso27002", "iso27002:2022", "iso-27002"),
	"NIST-CSF-2.0": ("nist-csf", "nist-csf-2.0", "nist-csf-20", "nistcsf", "csf"),
	"NCA-ECC-2": ("nca-ecc", "nca-ecc-2", "ecc", "ecc-2", "nca"),
	"KSA-PDPL": ("pdpl", "ksa-pdpl", "sa-pdpl"),
	"SAMA-CSF-1.0": ("sama", "sama-csf", "sama-csf-1.0"),
	"EU-GDPR": ("gdpr", "eu-gdpr"),
	"ISO-22301-2019": ("iso22301", "iso-22301"),
	"ISO-42001-2023": ("iso42001", "iso-42001"),
}
ALIAS = {a: code for code, names in FW_ALIASES.items() for a in names + (code.lower(),)}
SEV = {"critical": "Critical", "high": "High", "medium": "Medium", "low": "Low", "info": "Low"}
SEV_RANK = {"Critical": 4, "High": 3, "Medium": 2, "Low": 1}


def _guard():
	roles = set(frappe.get_roles())
	if not roles & {"System Manager", "GRC Manager", "GRC Integration"}:
		frappe.throw(_("The GRC Integration role is required to post findings."), frappe.PermissionError)


def resolve(source, framework, control_id):
	"""Return a list of AlphaX control codes for one evaluation."""
	fw, cid = (framework or "").strip(), (control_id or "").strip()
	maps = frappe.get_all("GRC Ingest Mapping", filters={"control_framework": ("in", (fw, fw.upper(), fw.lower()))},
		fields=["control_id", "control", "source"])
	maps = [m for m in maps if not m.source or m.source == source]
	exact = [m.control for m in maps if m.control_id.lower() == cid.lower()]
	if exact:
		return sorted(set(exact))
	prefix = sorted([m for m in maps if m.control_id.endswith("*") and cid.upper().startswith(m.control_id[:-1].upper())],
		key=lambda m: -len(m.control_id))
	if prefix:
		return [prefix[0].control]
	code = ALIAS.get(fw.lower())
	if code:
		from alphax_grc_suite.grc_governance.doctype.grc_requirement.grc_requirement import requirement_name

		candidates = [cid, f"A.{cid}" if code == "ISO-27001-2022" and not cid.startswith("A.") else None]
		if code == "NIST-CSF-2.0" and "-" in cid:
			candidates.append(cid.split("-")[0])  # PR.AA-01 -> PR.AA
		if code == "NCA-ECC-2" and cid.count("-") >= 2:
			candidates.append("-".join(cid.split("-")[:2]))  # 2-2-1 -> 2-2
		for c in filter(None, candidates):
			req = requirement_name(code, c)
			ctrls = frappe.get_all("GRC Control Mapping", filters={"requirement": req, "parenttype": "GRC Control"},
				pluck="parent", distinct=True)
			if ctrls:
				return sorted(set(ctrls))
	return []


def _check_for(source, control):
	code = f"EXT-{source}-{control}"[:140]
	if frappe.db.exists("GRC Check", code):
		return frappe.get_doc("GRC Check", code)
	title = frappe.db.get_value("GRC Control", control, "title") or control
	return frappe.get_doc({"doctype": "GRC Check", "check_code": code, "title": f"{source}: {title}"[:140],
		"check_type": "External", "external_source": source, "control": control, "enabled": 1, "frequency": "Manual",
		"severity": "Medium", "threshold": 0, "auto_finding": 1, "auto_evidence": 1,
		"description": _("Results posted by the {0} collector.").format(source)}).insert(ignore_permissions=True)


def process(doc):
	from alphax_grc_suite.monitoring.runner import _apply_exceptions, finalize

	payload = json.dumps(doc, sort_keys=True, default=str)
	digest = hashlib.sha256(payload.encode()).hexdigest()
	source = str(doc.get("source") or "").strip()
	resource = doc.get("resource") or {}
	evals = doc.get("evaluations") or []
	log = {"doctype": "GRC Ingest Log", "source": source[:140], "source_version": str(doc.get("source_version") or "")[:140],
		"run_id": str(doc.get("run_id") or "")[:140], "received_on": frappe.utils.now_datetime(),
		"resource_type": str(resource.get("type") or "")[:140], "resource_id": str(resource.get("id") or "")[:140],
		"evaluations": len(evals), "doc_hash": digest}
	if frappe.db.exists("GRC Ingest Log", {"doc_hash": digest}):
		return {"status": "duplicate", "run_id": log["run_id"]}
	missing = [k for k in ("source", "run_id", "resource", "evaluations") if not doc.get(k)]
	if missing or not resource.get("id"):
		log.update({"status": "Rejected", "message": f"Missing: {', '.join(missing) or 'resource.id'}"})
		frappe.get_doc(log).insert(ignore_permissions=True)
		return {"status": "rejected", "missing": missing or ["resource.id"]}

	groups, unmapped = {}, []
	for ev in evals:
		status = str(ev.get("status") or "").lower()
		if status not in ("pass", "fail", "not_applicable", "inconclusive", "skipped"):
			unmapped.append(f"{ev.get('control_id')} (bad status)")
			continue
		controls = resolve(source, ev.get("control_framework"), ev.get("control_id"))
		if not controls:
			unmapped.append(f"{ev.get('control_framework')}:{ev.get('control_id')}")
			continue
		for c in controls:
			groups.setdefault(c, []).append(ev)

	results = []
	for control, items in groups.items():
		chk = _check_for(source, control)
		started = time.time()
		fails = [e for e in items if str(e.get("status")).lower() == "fail"]
		passes = [e for e in items if str(e.get("status")).lower() == "pass"]
		violations = [{"resource_type": resource.get("type"), "resource": resource.get("id"), "region": resource.get("region"),
			"account": resource.get("account_id"), "control": f"{e.get('control_framework')}:{e.get('control_id')}",
			"severity": e.get("severity"), "message": (e.get("message") or "")[:500]} for e in fails]
		violations, suppressed = _apply_exceptions(chk.name, violations)
		worst = max([SEV.get(str(v.get("severity")).lower(), "Medium") for v in violations] or ["Low"], key=lambda x: SEV_RANK[x])
		if violations and SEV_RANK[worst] > SEV_RANK.get(chk.severity, 2):
			chk.db_set("severity", worst)
		status = "Fail" if violations else "Pass" if (passes or suppressed) else "Skipped"
		msg = _("{0} on {1}: {2} failed, {3} passed").format(source, resource.get("id"), len(violations), len(passes))
		if suppressed:
			msg += _("; {0} suppressed by approved exceptions").format(suppressed)
		run = finalize(chk, status, violations, msg, started, f"ingest:{source}:{log['run_id']}"[:140])
		results.append({"control": control, "check": chk.name, "status": status, "run": run.name})

	log.update({"status": "Processed" if not unmapped else "Partially Mapped", "mapped": len(evals) - len(unmapped),
		"unmapped": len(unmapped), "unmapped_ids": ", ".join(unmapped)[:2000] or None})
	frappe.get_doc(log).insert(ignore_permissions=True)
	return {"status": "processed", "controls": results, "unmapped": unmapped}


@frappe.whitelist(methods=["POST"])
def findings(**kwargs):
	_guard()
	data = {k: v for k, v in kwargs.items() if k != "cmd"}
	docs = data.get("documents")
	if isinstance(docs, str):
		docs = json.loads(docs)
	if docs is None:
		docs = [data]
	for d in docs:
		for k in ("resource", "evaluations"):
			if isinstance(d.get(k), str):
				d[k] = json.loads(d[k])
	if len(docs) > 500:
		frappe.throw(_("Send at most 500 documents per call."))
	return [process(d) for d in docs]
