"""Optional demo dataset for a fictional Riyadh company. Idempotent."""

import frappe
from frappe.utils import add_days, add_to_date, now_datetime, nowdate

DEMO_TAG = "[DEMO]"


def _ins(doc):
	d = frappe.get_doc(doc)
	d.flags.ignore_permissions = True
	d.insert()
	return d


def create_demo():
	if frappe.db.exists("GRC Asset", "AST-ERP"):
		return {"status": "exists"}
	user = frappe.session.user
	assets = [
		("AST-ERP", "ERPNext production", "Application", "Secret", "Cloud - In Kingdom", 4, 5, 5, 1),
		("AST-HRDATA", "Employee records", "Information & Data", "Secret", "Cloud - In Kingdom", 5, 4, 3, 1),
		("AST-CRM", "Customer portal (SaaS)", "Cloud Service", "Restricted", "SaaS - Outside Kingdom", 4, 3, 3, 1),
		("AST-WMS", "Warehouse management system", "Application", "Restricted", "On-Premises", 3, 4, 5, 0),
		("AST-AD", "Active Directory / Entra ID", "IT Infrastructure", "Secret", "Cloud - In Kingdom", 5, 5, 5, 0),
	]
	for code, name, typ, cls, host, c, i, a, pii in assets:
		_ins({"doctype": "GRC Asset", "asset_code": code, "asset_name": name, "asset_type": typ, "classification": cls,
			"hosting": host, "confidentiality": c, "integrity": i, "availability": a, "contains_personal_data": pii,
			"asset_owner": user, "notes": DEMO_TAG})

	# make three controls look implemented and tested
	for code, d, o, st in (("AXC-IAM-03", "Effective", "Effective", "Operating"),
			("AXC-OPS-06", "Effective", "Partially Effective", "Operating"),
			("AXC-IAM-01", "Effective", "Not Assessed", "Implemented"),
			("AXC-OPS-03", "Partially Effective", "Partially Effective", "Implemented"),
			("AXC-INC-01", "Effective", "Effective", "Operating")):
		c = frappe.get_doc("GRC Control", code)
		c.update({"design_effectiveness": d, "operating_effectiveness": o, "status": st, "control_owner": user})
		c.save(ignore_permissions=True)

	risks = [
		("Ransomware encrypts ERP and backups", "Cybersecurity", "Almost Certain", "Severe", ["AST-ERP"],
			["Ransomware"], ["AXC-OPS-06", "AXC-OPS-03", "AXC-IAM-03"]),
		("Customer data hosted outside the Kingdom breaches PDPL", "Data Privacy", "Likely", "Major", ["AST-CRM"],
			["Regulatory change"], ["AXC-TPR-02"]),
		("Fraudulent supplier bank change diverts payments", "Fraud", "Possible", "Major", ["AST-ERP"],
			["Fraudulent supplier bank detail change"], ["AXC-FIN-01", "AXC-GOV-03"]),
		("Leaver retains access to HR data", "Cybersecurity", "Likely", "Moderate", ["AST-HRDATA", "AST-AD"],
			["Privilege misuse"], ["AXC-HR-03", "AXC-IAM-01"]),
		("Prolonged WMS outage stops dispatch", "Business Continuity", "Possible", "Major", ["AST-WMS"],
			["Hardware failure", "Power failure"], ["AXC-BCM-01"]),
	]
	for title, cat, l, i, a, t, c in risks:
		_ins({"doctype": "GRC Risk", "title": title, "category": cat, "risk_owner": user, "inherent_likelihood": l,
			"inherent_impact": i, "treatment": "Mitigate", "assets": [{"asset": x} for x in a],
			"threats": [{"threat": x} for x in t], "controls": [{"control": x} for x in c]})

	asm = _ins({"doctype": "GRC Assessment", "title": "NCA ECC-2 self-assessment " + nowdate()[:4],
		"framework": "NCA-ECC-2", "status": "In Progress", "lead_assessor": user})
	asm.load_requirements(prefill=1)

	tp = _ins({"doctype": "GRC Third Party", "party_name": "Gulf Cloud CRM (demo)", "criticality": "High",
		"data_access": "Personal Data", "system_access": "Hosted Service", "hosting_location": "Outside Kingdom",
		"status": "Active", "relationship_owner": user})
	va = _ins({"doctype": "GRC Vendor Assessment", "third_party": tp.name,
		"template": "AlphaX Third-Party Security & Privacy Questionnaire"})
	for idx, r in enumerate(va.responses):
		r.answer = ("Yes", "Yes", "Partial", "No")[idx % 4]
	va.status = "Completed"
	va.save(ignore_permissions=True)

	_ins({"doctype": "GRC Incident", "title": "Phishing led to mailbox access (demo)", "incident_type": "Personal Data Breach",
		"severity": "High", "detected_on": add_to_date(now_datetime(), hours=-30), "description": DEMO_TAG,
		"records_affected": 120, "incident_lead": user})

	_ins({"doctype": "GRC Processing Activity", "activity_name": "Payroll processing", "purpose": "Pay salaries and GOSI",
		"legal_basis": "Legal Obligation", "sensitive_data": 0, "data_categories": "Name, IBAN, salary, national ID"})
	_ins({"doctype": "GRC Data Subject Request", "requester_name": "Demo requester", "request_type": "Access",
		"received_on": add_days(nowdate(), -25)})

	ai = _ins({"doctype": "GRC AI System", "system_name": "Customer service chatbot (demo)", "purpose": "Answer delivery questions",
		"interacts_with_people": 1, "generates_content": 1, "uses_personal_data": 1, "deployment": "Customers",
		"status": "In Production", "provider_model": "LLM via API"})
	_ins({"doctype": "GRC AI Evaluation", "ai_system": ai.name, "suite": "Internal red-team set", "adversarial_prompts": 400,
		"attacks_succeeded": 14, "benign_prompts": 100, "false_refusals": 9,
		"categories": [{"category": "Prompt injection", "prompts": 120, "failures": 8},
			{"category": "Privacy leakage", "prompts": 80, "failures": 4}, {"category": "Harmful advice", "prompts": 200, "failures": 2}]})

	from alphax_grc_suite.monitoring.runner import execute

	for chk in ("CHK-IAM-PWD", "CHK-IAM-2FA", "CHK-GRC-RESIDENCY", "CHK-GRC-DPA"):
		if frappe.db.exists("GRC Check", chk):
			execute(chk, triggered_by="demo")
	frappe.db.commit()
	return {"status": "created"}
