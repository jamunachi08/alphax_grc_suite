# Copyright (c) 2026, Neotec Integrated Solutions
"""Built-in AI automations. Seeded once; a customer's edits are never overwritten."""

import frappe

M = lambda *pairs: [{"output_key": k, "target_field": k} for k in pairs]

AUTOMATIONS = [
	dict(automation_code="incident-triage", title="Triage new incidents", title_ar="فرز الحوادث الجديدة", category="Incidents",
		trigger="On Create", reference_doctype="GRC Incident", skill="auto_incident_triage", context_builder="Incident",
		apply_mode="Suggest only", notify_field="incident_lead", notify_role="Data Protection Officer", minutes_saved=20,
		description="Classifies a new incident, flags PDPL (72-hour SDAIA) and NCA notification, and gives first containment steps. Urgent breaches notify the incident lead and the data protection officer at once.",
		mappings=M("incident_type", "severity", "personal_data_involved", "regulator_notify_required", "nca_notify_required", "data_categories")),
	dict(automation_code="risk-enrich", title="Complete new risk statements", title_ar="استكمال بيانات المخاطر الجديدة", category="Risk",
		trigger="On Create", reference_doctype="GRC Risk", skill="auto_risk_enrich", context_builder="Risk",
		apply_mode="Apply to empty fields when confident", min_confidence=85, notify_field="risk_owner", minutes_saved=15,
		description="Writes cause, event and consequence, picks category, inherent likelihood and impact and a treatment, adds an Arabic title, and warns about duplicates. Fills empty fields only when confident.",
		mappings=M("cause", "event", "consequence", "category", "inherent_likelihood", "inherent_impact", "treatment", "treatment_notes", "title_ar")),
	dict(automation_code="action-closure-check", title="Check evidence when an action is marked done", title_ar="فحص الأدلة عند إنجاز الإجراء", category="Compliance",
		trigger="On Change", reference_doctype="GRC Action", watch_fields="status", condition='doc.status == "Pending Verification"',
		skill="auto_action_closure", context_builder="Action Closure", apply_mode="Apply to empty fields when confident", min_confidence=75,
		notify_field="verified_by", notify_role="GRC Manager", minutes_saved=15,
		description="When an owner sends an action for verification, judges whether the evidence shows the issue is fixed and recommends close, reject or extend for the verifier.",
		mappings=M("closure_evidence_review", "closure_recommendation", "recommendation_reason")),
	dict(automation_code="alert-triage", title="Triage monitoring alerts", title_ar="فرز تنبيهات المراقبة", category="Monitoring",
		trigger="On Create", reference_doctype="GRC Monitoring Alert", skill="auto_alert_triage", context_builder="Monitoring Alert",
		apply_mode="Suggest only", notify_role="Internal Auditor", minutes_saved=20, dedupe_field="check", cooldown_hours=12,
		description="Classifies each new alert as a false positive, a repeat of a known issue or a new issue, and proposes the next step.",
		mappings=M("classification", "decision")),
	dict(automation_code="vendor-assessment-review", title="Review vendor assessment answers", title_ar="مراجعة إجابات تقييم الموردين", category="Third Parties",
		trigger="On Change", reference_doctype="GRC Vendor Assessment", watch_fields="status", condition='doc.status == "In Review"',
		skill="auto_vendor_review", context_builder="Vendor Assessment", apply_mode="Suggest only", notify_field="assessor", minutes_saved=45,
		description="Finds weak answers, missing evidence and Saudi requirement gaps, drafts the recommendation and the follow-up questions.",
		mappings=M("recommendation")),
	dict(automation_code="dsr-triage", title="Triage data subject requests", title_ar="فرز طلبات أصحاب البيانات", category="Privacy",
		trigger="On Create", reference_doctype="GRC Data Subject Request", skill="auto_dsr_triage", context_builder="Data Subject Request",
		apply_mode="Suggest only", notify_field="assigned_to", notify_role="Data Protection Officer", minutes_saved=20,
		description="Confirms the request type, links the processing activity, drafts the response and lists the PDPL steps and deadline.",
		mappings=M("request_type", "processing_activity", "response_summary")),
	dict(automation_code="third-party-profile", title="Profile new third parties", title_ar="تصنيف الأطراف الخارجية الجديدة", category="Third Parties",
		trigger="On Create", reference_doctype="GRC Third Party", skill="auto_third_party_profile", context_builder="Third Party",
		apply_mode="Suggest only", notify_field="relationship_owner", minutes_saved=20,
		description="Rates criticality, data and system access and hosting from the services described, and lists missing contract protections.",
		mappings=M("criticality", "data_access", "system_access", "hosting_location")),
	dict(automation_code="exception-review", title="Advise on exception requests", title_ar="المشورة في طلبات الاستثناء", category="Compliance",
		trigger="On Create", reference_doctype="GRC Exception", condition='doc.status == "Pending"', skill="auto_exception_review",
		context_builder="Exception", apply_mode="Advice only", notify_role="GRC Manager", minutes_saved=15,
		description="Tells the approver whether the justification, compensating control and validity period hold up, and flags repeated exceptions."),
	dict(automation_code="policy-review-prep", title="Prepare policy reviews", title_ar="تحضير مراجعة السياسات", category="Governance",
		trigger="Daily", reference_doctype="GRC Policy", schedule_filters='{"status": "Published", "next_review_date": ["<=", "$today+30"]}',
		skill="auto_policy_review", context_builder="Policy Review", apply_mode="Suggest only", notify_field="policy_owner",
		cooldown_hours=720, max_runs_per_day=10, minutes_saved=60,
		description="Thirty days before a policy's review date, compares it with the year's regulatory changes and drafts what should change.",
		mappings=M("change_summary")),
	dict(automation_code="check-failure-remediation", title="Explain failed control checks", title_ar="شرح إخفاق فحوص الضوابط", category="Monitoring",
		trigger="On Create", reference_doctype="GRC Check Run", condition='doc.status == "Fail"', skill="auto_check_remediation",
		context_builder="Check Failure", apply_mode="Advice only", dedupe_field="check", cooldown_hours=72, notify_role="GRC Analyst", minutes_saved=20,
		description="When an automated check fails, explains the likely cause and the fix, and says whether it is new, a repeat or a broken check."),
	dict(automation_code="finding-action-plan", title="Propose remediation plans for findings", title_ar="اقتراح خطط معالجة الملاحظات", category="Internal Audit",
		trigger="On Create or Change", reference_doctype="GRC Finding", watch_fields="is_draft_observation,status",
		condition='not doc.is_draft_observation and doc.status == "Open" and not doc.open_actions', skill="auto_finding_actions",
		context_builder="Finding Action Plan", handler="Create Actions", apply_mode="Suggest only", notify_field="finding_owner", minutes_saved=30,
		description="Proposes up to five remediation actions for a confirmed finding, learning from actions that closed similar findings. Accepted items become actions.",
		mappings=M("root_cause_category", "theme")),
	dict(automation_code="weekly-briefing", title="Weekly GRC briefing", title_ar="الإحاطة الأسبوعية للحوكمة", category="Digest",
		trigger="Weekly", skill="auto_weekly_digest", context_builder="Digest", handler="Send Digest", apply_mode="Advice only",
		cooldown_hours=0, max_runs_per_day=1, minutes_saved=60,
		description="Every week, writes a short briefing for GRC managers: what got worse, what needs a decision and the top five actions."),
]


def _eval_set(spec):
	name = f"Automation: {spec['title']}"[:140]
	if not frappe.db.exists("GRC AI Eval Set", name):
		frappe.get_doc({"doctype": "GRC AI Eval Set", "set_name": name, "skill": spec["skill"], "threshold": 75,
			"collect_from_reviews": 1, "max_cases": 60}).insert(ignore_permissions=True)
	return name


def seed():
	for spec in AUTOMATIONS:
		code = spec["automation_code"]
		if frappe.db.exists("GRC AI Automation", code) and not frappe.db.get_value("GRC AI Automation", code, "eval_set") \
			and frappe.db.exists("GRC AI Skill", spec["skill"]):
			frappe.db.set_value("GRC AI Automation", code, "eval_set", _eval_set(spec), update_modified=False)
	for spec in AUTOMATIONS:
		if frappe.db.exists("GRC AI Automation", spec["automation_code"]):
			continue
		if not frappe.db.exists("GRC AI Skill", spec["skill"]):
			continue
		if spec.get("reference_doctype") and not frappe.db.exists("DocType", spec["reference_doctype"]):
			continue
		doc = frappe.get_doc({"doctype": "GRC AI Automation", "enabled": 1, "eval_set": _eval_set(spec), **spec})
		doc.insert(ignore_permissions=True)
