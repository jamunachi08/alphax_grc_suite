# Copyright (c) 2026, Neotec Integrated Solutions
"""2.10 seed: ESG metric library, PDPL consent purposes, Saudi regulator sources (off until their pages are
confirmed), four starter agents (off) and identity defaults. Idempotent; existing records are never changed."""

import frappe

# code, title, Arabic, pillar, topic, unit, better when, references
ESG = [
	("E-GHG-1", "Scope 1 greenhouse gas emissions", "انبعاثات النطاق 1 من غازات الدفيئة", "Environmental", "Climate", "tCO2e", "Lower", "GRI 305-1; ISSB S2"),
	("E-GHG-2", "Scope 2 greenhouse gas emissions (location-based)", "انبعاثات النطاق 2 (حسب الموقع)", "Environmental", "Climate", "tCO2e", "Lower", "GRI 305-2; ISSB S2"),
	("E-GHG-3", "Scope 3 greenhouse gas emissions", "انبعاثات النطاق 3", "Environmental", "Climate", "tCO2e", "Lower", "GRI 305-3; ISSB S2"),
	("E-GHG-INT", "Emissions intensity", "كثافة الانبعاثات", "Environmental", "Climate", "tCO2e per SAR million revenue", "Lower", "GRI 305-4"),
	("E-ENERGY", "Total energy consumption", "إجمالي استهلاك الطاقة", "Environmental", "Energy", "MWh", "Lower", "GRI 302-1"),
	("E-RENEW", "Renewable share of energy", "حصة الطاقة المتجددة", "Environmental", "Energy", "%", "Higher", "GRI 302-1"),
	("E-WATER", "Water withdrawal", "سحب المياه", "Environmental", "Water", "m3", "Lower", "GRI 303-3"),
	("E-WATER-RE", "Water recycled or reused", "المياه المعاد تدويرها أو استخدامها", "Environmental", "Water", "%", "Higher", "GRI 303-3"),
	("E-WASTE", "Waste generated", "النفايات المتولدة", "Environmental", "Waste", "t", "Lower", "GRI 306-3"),
	("E-WASTE-RE", "Waste diverted from disposal", "النفايات المحولة عن الطمر", "Environmental", "Waste", "%", "Higher", "GRI 306-4"),
	("E-FINES", "Environmental fines and penalties", "الغرامات البيئية", "Environmental", "Compliance", "SAR", "Lower", "GRI 2-27"),
	("S-HEADCOUNT", "Total employees", "إجمالي الموظفين", "Social", "Workforce", "people", "Disclosure only", "GRI 2-7"),
	("S-SAUDI", "Saudization rate", "نسبة التوطين", "Social", "Workforce", "%", "Higher", "Nitaqat"),
	("S-WOMEN", "Women in the workforce", "نسبة النساء في القوى العاملة", "Social", "Diversity", "%", "Higher", "GRI 405-1"),
	("S-WOMEN-MGT", "Women in management", "نسبة النساء في الإدارة", "Social", "Diversity", "%", "Higher", "GRI 405-1"),
	("S-TURNOVER", "Employee turnover", "معدل دوران الموظفين", "Social", "Workforce", "%", "Lower", "GRI 401-1"),
	("S-TRAINING", "Training hours per employee", "ساعات التدريب لكل موظف", "Social", "Development", "hours", "Higher", "GRI 404-1"),
	("S-LTIFR", "Lost-time injury frequency rate", "معدل تكرار الإصابات المضيعة للوقت", "Social", "Health and safety", "per million hours", "Lower", "GRI 403-9"),
	("S-FATAL", "Work-related fatalities", "الوفيات المرتبطة بالعمل", "Social", "Health and safety", "count", "Lower", "GRI 403-9"),
	("S-PAY", "Gender pay ratio (women to men)", "نسبة الأجور بين الجنسين", "Social", "Diversity", "ratio", "Higher", "GRI 405-2"),
	("S-COMPLAINTS", "Customer complaints resolved within target time", "الشكاوى المعالجة ضمن المدة المستهدفة", "Social", "Customers", "%", "Higher", "SAMA customer protection"),
	("S-PRIVACY", "Personal data breaches notified", "حوادث تسرب البيانات الشخصية المبلغ عنها", "Social", "Privacy", "count", "Lower", "GRI 418-1; PDPL"),
	("S-COMMUNITY", "Community investment", "الاستثمار المجتمعي", "Social", "Community", "SAR", "Higher", "GRI 201-1"),
	("G-INDEP", "Independent board members", "أعضاء مجلس الإدارة المستقلون", "Governance", "Board", "%", "Higher", "GRI 2-9; CMA Corporate Governance Regulations"),
	("G-WOMEN-BOARD", "Women on the board", "نسبة النساء في مجلس الإدارة", "Governance", "Board", "%", "Higher", "GRI 405-1"),
	("G-MEETINGS", "Board meetings held", "اجتماعات مجلس الإدارة المنعقدة", "Governance", "Board", "count", "Disclosure only", "CMA Corporate Governance Regulations"),
	("G-ATTEND", "Board meeting attendance", "نسبة حضور اجتماعات المجلس", "Governance", "Board", "%", "Higher", "GRI 2-9"),
	("G-ETHICS-TRAIN", "Employees trained on ethics and anti-corruption", "الموظفون المدربون على النزاهة ومكافحة الفساد", "Governance", "Ethics", "%", "Higher", "GRI 205-2"),
	("G-CORRUPTION", "Confirmed corruption incidents", "حوادث الفساد المؤكدة", "Governance", "Ethics", "count", "Lower", "GRI 205-3"),
	("G-WHISTLE", "Whistleblowing reports received", "بلاغات الإبلاغ عن المخالفات المستلمة", "Governance", "Ethics", "count", "Disclosure only", "GRI 2-26"),
	("G-CYBER", "Significant cybersecurity incidents", "حوادث الأمن السيبراني الجوهرية", "Governance", "Cybersecurity", "count", "Lower", "NCA ECC"),
	("G-ESG-OVERSIGHT", "Board-level ESG oversight in place", "إشراف مجلس الإدارة على الاستدامة", "Governance", "Board", "yes or no", "Disclosure only", "ISSB S1"),
]

PURPOSES = [
	("MKT-EMAIL", "Marketing messages", "الرسائل التسويقية", "Consent", 730, 0,
		"I agree to receive offers and news by email and SMS. I can withdraw at any time.",
		"أوافق على تلقي العروض والأخبار عبر البريد الإلكتروني والرسائل النصية، ويمكنني سحب موافقتي في أي وقت."),
	("WEB-ANALYTICS", "Website analytics cookies", "ملفات تعريف الارتباط التحليلية", "Consent", 365, 0,
		"I agree to analytics cookies that help improve this website.",
		"أوافق على ملفات تعريف الارتباط التحليلية التي تساعد في تحسين هذا الموقع."),
	("SENSITIVE-DATA", "Processing of sensitive personal data", "معالجة البيانات الشخصية الحساسة", "Explicit Consent", 0, 1,
		"I explicitly agree to the processing of my sensitive personal data for the purpose described.",
		"أوافق صراحةً على معالجة بياناتي الشخصية الحساسة للغرض الموضح."),
]

SOURCES = [
	("SAMA news and circulars", "SAMA", "https://www.sama.gov.sa", "circular|تعميم|rules|قواعد|instruction"),
	("CMA rules and announcements", "CMA", "https://cma.org.sa", "rule|regulation|لائحة|قرار"),
	("NCA regulatory documents", "NCA", "https://nca.gov.sa", "control|ضوابط|regulat|framework"),
	("SDAIA data protection", "SDAIA", "https://sdaia.gov.sa", "pdpl|personal data|البيانات الشخصية|regulation"),
	("ZATCA announcements", "ZATCA", "https://zatca.gov.sa", "e-invoic|الفوترة|regulation|قرار"),
	("Insurance Authority regulations", "IA", "https://www.ia.gov.sa", "regulation|circular|تعميم|لائحة"),
]

AGENTS = [
	("Evidence Collector", "Evidence Collector", "Act on low-risk steps", "Daily",
		"Runs connectors whose evidence is stale or failed and reminds owners of evidence that expires within 30 days."),
	("Control Monitor", "Control Monitor", "Act on low-risk steps", "Daily",
		"Watches control checks, tells owners when a control starts failing, reruns stale checks and proposes findings."),
	("Owner Chaser", "Owner Chaser", "Act on low-risk steps", "Daily",
		"Reminds owners of overdue actions, findings, regulatory requirements and monitoring runs, and escalates after the set days."),
	("Remediation Planner", "Remediation Planner", "Propose only", "Daily",
		"Drafts a corrective action for every open critical or high finding that has none, for approval."),
]


def seed_all():
	better_map = {"Lower": "Lower is Better", "Higher": "Higher is Better", "Disclosure only": "Disclosure Only"}
	for code, title, ar, pillar, topic, unit, better, refs in ESG:
		if not frappe.db.exists("GRC ESG Metric", title):
			frappe.get_doc({"doctype": "GRC ESG Metric", "metric_name": title, "metric_name_ar": ar, "pillar": pillar, "topic": topic,
				"unit": unit, "direction": better_map[better], "reference": f"{code}; {refs}", "active": 1}).insert(ignore_permissions=True)
	for code, title, ar, basis, expiry, explicit, en_text, ar_text in PURPOSES:
		if not frappe.db.exists("GRC Consent Purpose", code):
			frappe.get_doc({"doctype": "GRC Consent Purpose", "purpose_code": code, "title": title, "title_ar": ar, "lawful_basis": basis,
				"expires_after_days": expiry, "require_explicit": explicit, "description": en_text, "description_ar": ar_text, "active": 1}).insert(ignore_permissions=True)
	for name, reg, url, pattern in SOURCES:
		if not frappe.db.exists("GRC Regulatory Source", name) and frappe.db.exists("GRC Regulator", reg):
			frappe.get_doc({"doctype": "GRC Regulatory Source", "source_name": name, "regulator": reg, "url": url, "link_pattern": pattern,
				"source_type": "Web page links", "enabled": 0,
				"notes": "Starter source: point it at the regulator's publications listing page and check the link pattern before enabling."}).insert(ignore_permissions=True)
	for name, kind, autonomy, sched, desc in AGENTS:
		if not frappe.db.exists("GRC Agent", name):
			frappe.get_doc({"doctype": "GRC Agent", "agent_name": name, "agent_type": kind, "autonomy": autonomy, "schedule": sched,
				"accountable_user": "Administrator", "description": desc, "enabled": 0, "max_actions": 20, "escalate_after_days": 7}).insert(ignore_permissions=True)
	s = frappe.get_single("GRC Identity Settings")
	if not (s.mfa_roles or "").strip():
		from alphax_grc_suite.grc_automation.doctype.grc_identity_settings.grc_identity_settings import DEFAULT_ROLES

		s.mfa_roles = "\n".join(DEFAULT_ROLES)
		s.flags.ignore_permissions = True
		s.save()
