# Copyright (c) 2026, Neotec Integrated Solutions
"""2.6 seeds: guided journeys, an example responsibility matrix and the bundled ATT&CK catalogue."""

import json

import frappe

L, N, P, R = "List", "New", "Page", "Report"
F = {"Foundation": "التأسيس", "Assess": "التقييم", "Treat": "المعالجة", "Operate": "التشغيل", "Assure": "التأكيد"}

# (phase, step EN, step AR, opens, target, guidance EN, guidance AR, optional)
COMMON_START = [
	("Foundation", "Define scope and context", "تحديد النطاق والسياق", L, "GRC Context Issue",
		"Record the internal and external issues and the business units in scope.", "سجّل القضايا الداخلية والخارجية ووحدات العمل ضمن النطاق.", 0),
	("Foundation", "Name the owners (RACI)", "تحديد المسؤوليات (RACI)", L, "GRC Responsibility Matrix",
		"Agree who is responsible, accountable, consulted and informed for each activity.", "اتفق على المسؤول والمساءَل والمستشار والمُبلَّغ لكل نشاط.", 0),
	("Foundation", "Build the asset inventory", "بناء سجل الأصول", L, "GRC Asset",
		"List systems, data and services with owner and classification.", "أدرج الأنظمة والبيانات والخدمات مع المالك والتصنيف.", 0),
]

JOURNEYS = [
	{"template_name": "NCA ECC-2 Compliance", "template_name_ar": "الامتثال لضوابط NCA ECC-2", "category": "Cybersecurity",
		"framework": "NCA-ECC-2", "estimated_weeks": 24,
		"description": "From scoping to evidence-backed compliance with the NCA Essential Cybersecurity Controls.",
		"description_ar": "من تحديد النطاق إلى امتثال مدعوم بالأدلة لضوابط الأمن السيبراني الأساسية.",
		"steps": COMMON_START + [
			("Assess", "Run the gap assessment", "إجراء تقييم الفجوات", L, "GRC Assessment",
				"Answer every ECC control; assign domains to their owners.", "أجب عن كل ضابط وأسند المجالات إلى مالكيها.", 0),
			("Assess", "Assess cybersecurity risks", "تقييم المخاطر السيبرانية", L, "GRC Risk",
				"Rate the risks behind each gap and agree the treatment.", "قيّم المخاطر المرتبطة بكل فجوة واتفق على المعالجة.", 0),
			("Treat", "Adopt the NCA policy set", "اعتماد سياسات الهيئة", P, "grc-nca-templates",
				"Adopt and tailor the policies, procedures and standards.", "اعتمد السياسات والإجراءات والمعايير وخصّصها.", 0),
			("Treat", "Implement and map controls", "تطبيق الضوابط وربطها", L, "GRC Control",
				"Implement controls and map them to ECC requirements.", "طبّق الضوابط واربطها بمتطلبات الضوابط الأساسية.", 0),
			("Treat", "Track remediation actions", "متابعة إجراءات المعالجة", L, "GRC Action",
				"Every gap gets an owner and a due date.", "لكل فجوة مالك وتاريخ استحقاق.", 0),
			("Operate", "Collect evidence", "جمع الأدلة", L, "GRC Evidence",
				"Attach current evidence to each implemented control.", "أرفق دليلاً حديثاً لكل ضابط مطبّق.", 0),
			("Operate", "Prioritise vulnerabilities", "ترتيب أولويات الثغرات", L, "GRC Vulnerability",
				"Fix known-exploited (P1) vulnerabilities first.", "عالج الثغرات المستغلة فعلياً (P1) أولاً.", 0),
			("Assure", "Clear the quality scan", "معالجة نتائج فحص الجودة", P, "grc-quality-scan",
				"Resolve errors before reporting compliance.", "عالج الأخطاء قبل الإبلاغ عن الامتثال.", 0),
			("Assure", "Report to management", "رفع التقرير للإدارة", L, "GRC Board Report",
				"Present compliance %, open gaps and top risks.", "اعرض نسبة الامتثال والفجوات المفتوحة وأهم المخاطر.", 0),
		]},
	{"template_name": "SAMA Cyber Security Framework", "template_name_ar": "إطار الأمن السيبراني لساما", "category": "Cybersecurity",
		"framework": "SAMA-CSF-1.0", "estimated_weeks": 20,
		"description": "Reach the target maturity level of the SAMA Cyber Security Framework.",
		"description_ar": "الوصول إلى مستوى النضج المستهدف في إطار الأمن السيبراني لساما.",
		"steps": COMMON_START + [
			("Assess", "Self-assess maturity by subdomain", "التقييم الذاتي للنضج لكل مجال فرعي", L, "GRC SAMA Assessment",
				"Score current and target maturity for each subdomain.", "حدّد مستوى النضج الحالي والمستهدف لكل مجال فرعي.", 0),
			("Assess", "Register third-party and outsourcing", "تسجيل الأطراف الثالثة والإسناد", L, "GRC Third Party Contract",
				"Flag material outsourcing and record regulator notification.", "حدّد الإسناد الجوهري وسجّل إخطار الجهة الرقابية.", 0),
			("Treat", "Close maturity gaps", "سد فجوات النضج", L, "GRC Action", "Plan actions for subdomains below target.",
				"خطط الإجراءات للمجالات الفرعية دون المستهدف.", 0),
			("Treat", "Request waivers where needed", "طلب الاستثناءات عند الحاجة", L, "GRC SAMA Waiver",
				"Document justified waivers with compensating controls.", "وثّق الاستثناءات المبررة مع الضوابط التعويضية.", 1),
			("Operate", "Test resilience", "اختبار المرونة", L, "GRC DR Test", "Run and record recovery tests.", "نفّذ اختبارات الاستعادة وسجّلها.", 0),
			("Assure", "Prepare SAMA deliverables", "إعداد مخرجات ساما", L, "GRC SAMA Deliverable",
				"Assemble the submission pack.", "جهّز حزمة التقديم.", 0),
		]},
	{"template_name": "PDPL Readiness", "template_name_ar": "الجاهزية لنظام حماية البيانات الشخصية", "category": "Privacy",
		"framework": "KSA-PDPL", "estimated_weeks": 12,
		"description": "Put the Personal Data Protection Law obligations into practice.",
		"description_ar": "تطبيق التزامات نظام حماية البيانات الشخصية عملياً.",
		"steps": [
			("Foundation", "Map processing activities", "حصر أنشطة المعالجة", L, "GRC Processing Activity",
				"Record purpose, legal basis, data categories and retention.", "سجّل الغرض والأساس النظامي وفئات البيانات ومدة الاحتفاظ.", 0),
			("Foundation", "Classify personal data assets", "تصنيف أصول البيانات الشخصية", L, "GRC Asset",
				"Mark assets holding personal or sensitive data.", "حدّد الأصول التي تحتوي بيانات شخصية أو حساسة.", 0),
			("Assess", "Run DPIAs for high-risk processing", "تقييم الأثر للمعالجة عالية المخاطر", L, "GRC DPIA",
				"Assess impact before high-risk processing starts.", "قيّم الأثر قبل بدء المعالجة عالية المخاطر.", 0),
			("Assess", "Check processors and transfers", "مراجعة المعالجين والنقل", L, "GRC Third Party",
				"Every processor needs a data processing agreement; check cross-border transfers.", "يلزم اتفاق معالجة مع كل معالج؛ وراجع النقل خارج المملكة.", 0),
			("Treat", "Publish the privacy policy", "نشر سياسة الخصوصية", L, "GRC Policy", "Approve and publish the policy and notices.",
				"اعتمد السياسة والإشعارات وانشرها.", 0),
			("Operate", "Handle data subject requests", "معالجة طلبات أصحاب البيانات", L, "GRC Data Subject Request",
				"Track each request to closure within the deadline.", "تابع كل طلب حتى إغلاقه ضمن المهلة.", 0),
			("Operate", "Prepare breach response", "الاستعداد للاستجابة للتسرب", L, "GRC Incident",
				"Know who notifies the authority and within what time.", "حدّد من يُخطر الجهة المختصة وخلال أي مدة.", 0),
			("Assure", "Assess against PDPL", "التقييم مقابل النظام", L, "GRC Assessment", "Confirm each obligation with evidence.",
				"أكّد كل التزام بالأدلة.", 0),
		]},
	{"template_name": "ISO 27001 Certification", "template_name_ar": "الحصول على شهادة ISO 27001", "category": "Certification",
		"framework": "ISO-27001-2022", "estimated_weeks": 30,
		"description": "Build and certify an information security management system.",
		"description_ar": "بناء نظام إدارة أمن المعلومات واعتماده.",
		"steps": COMMON_START + [
			("Foundation", "List interested parties", "تحديد الأطراف المعنية", L, "GRC Interested Party",
				"Capture their needs and the legal requirements (clause 4.2).", "سجّل احتياجاتهم والمتطلبات النظامية (البند 4.2).", 0),
			("Foundation", "Set security objectives", "تحديد أهداف أمن المعلومات", L, "GRC Security Objective",
				"Measurable objectives with owner and date (clause 6.2).", "أهداف قابلة للقياس مع مالك وتاريخ (البند 6.2).", 0),
			("Assess", "Risk assessment and treatment", "تقييم المخاطر ومعالجتها", L, "GRC Risk", "Assess risks and choose Annex A controls.",
				"قيّم المخاطر واختر ضوابط الملحق (أ).", 0),
			("Assess", "Statement of Applicability", "بيان قابلية التطبيق", R, "GRC Statement of Applicability",
				"Justify every included and excluded control.", "برّر كل ضابط مشمول أو مستبعد.", 0),
			("Treat", "Approve the ISMS documents", "اعتماد وثائق النظام", L, "GRC ISMS Document Register",
				"Policies, procedures and records under document control.", "السياسات والإجراءات والسجلات تحت ضبط الوثائق.", 0),
			("Operate", "Train and raise awareness", "التدريب والتوعية", L, "GRC Training Record", "Record training for everyone in scope.",
				"سجّل التدريب لجميع من في النطاق.", 0),
			("Assure", "Internal audit", "التدقيق الداخلي", L, "GRC Audit Engagement", "Audit the ISMS before certification.",
				"دقّق النظام قبل التقييم الخارجي.", 0),
			("Assure", "Management review", "مراجعة الإدارة", L, "GRC Management Review", "Hold and minute the review (clause 9.3).",
				"اعقد المراجعة ووثّق محضرها (البند 9.3).", 0),
			("Assure", "Certification audit", "تدقيق الاعتماد", L, "GRC Assessment",
				"Record conformities and nonconformities from the certification body.", "سجّل المطابقات وعدم المطابقات من جهة الاعتماد.", 0),
		]},
	{"template_name": "ISO 22301 Business Continuity", "template_name_ar": "استمرارية الأعمال ISO 22301", "category": "Resilience",
		"framework": "ISO-22301-2019", "estimated_weeks": 16,
		"description": "Analyse impact, plan recovery and prove it works.",
		"description_ar": "تحليل الأثر وتخطيط الاستعادة وإثبات فعاليتها.",
		"steps": [
			("Foundation", "Define continuity scope", "تحديد نطاق الاستمرارية", L, "GRC Context Issue",
				"Products, services and sites in scope.", "المنتجات والخدمات والمواقع ضمن النطاق.", 0),
			("Assess", "Business impact analysis", "تحليل أثر الأعمال", L, "GRC Business Impact Analysis",
				"Set recovery time and recovery point objectives.", "حدّد أهداف زمن ونقطة الاستعادة.", 0),
			("Assess", "Continuity risks", "مخاطر الاستمرارية", L, "GRC Risk", "Assess disruption scenarios.", "قيّم سيناريوهات التعطل.", 0),
			("Treat", "Write continuity plans", "إعداد خطط الاستمرارية", L, "GRC Continuity Plan", "One plan per critical activity.",
				"خطة لكل نشاط حرج.", 0),
			("Operate", "Exercise the plans", "تمرين الخطط", L, "GRC Exercise", "Run tabletop and live exercises.", "نفّذ تمارين مكتبية وفعلية.", 0),
			("Operate", "Test disaster recovery", "اختبار التعافي من الكوارث", L, "GRC DR Test", "Prove recovery within target times.",
				"أثبت الاستعادة ضمن الأزمنة المستهدفة.", 0),
			("Assure", "Management review", "مراجعة الإدارة", L, "GRC Management Review", "Review results and improvements.",
				"راجع النتائج والتحسينات.", 0),
		]},
	{"template_name": "Internal Audit Function Setup", "template_name_ar": "تأسيس وظيفة التدقيق الداخلي", "category": "Internal Audit",
		"framework": None, "estimated_weeks": 10,
		"description": "Stand up an internal audit function aligned with the Global Internal Audit Standards.",
		"description_ar": "تأسيس وظيفة تدقيق داخلي متوافقة مع المعايير العالمية للتدقيق الداخلي.",
		"steps": [
			("Foundation", "Approve the audit charter", "اعتماد ميثاق التدقيق", L, "GRC GIAS Standard",
				"Board-approved mandate, independence and reporting line.", "تفويض معتمد من المجلس والاستقلالية وخط الإبلاغ.", 0),
			("Foundation", "Build the audit universe", "بناء عالم التدقيق", L, "GRC Auditable Entity",
				"List auditable entities and score their risk.", "أدرج الجهات القابلة للتدقيق وقيّم مخاطرها.", 0),
			("Assess", "Risk-based annual plan", "الخطة السنوية المبنية على المخاطر", L, "GRC Audit Plan",
				"Plan engagements from the highest risks down.", "خطط المهام بدءاً من أعلى المخاطر.", 0),
			("Operate", "Run engagements", "تنفيذ المهام", L, "GRC Audit Engagement", "Plan, field work, report, follow-up.",
				"التخطيط والعمل الميداني والتقرير والمتابعة.", 0),
			("Operate", "Follow up findings", "متابعة الملاحظات", L, "GRC Finding", "Track management actions to closure.",
				"تابع إجراءات الإدارة حتى الإغلاق.", 0),
			("Assure", "Report to the audit committee", "الرفع للجنة المراجعة", L, "GRC Audit Committee Meeting",
				"Present plan progress and significant findings.", "اعرض تقدم الخطة والملاحظات الجوهرية.", 0),
			("Assure", "Quality assurance review", "مراجعة ضمان الجودة", L, "GRC QA Review", "Internal assessment of conformance with the standards.",
				"تقييم داخلي لمدى التوافق مع المعايير.", 0),
		]},
]

RACI_EXAMPLE = {
	"title": "Information Security Governance (example)", "title_ar": "حوكمة أمن المعلومات (مثال)", "status": "Draft",
	"scope": "Example matrix: edit the roles to match your organisation.",
	"activities": [
		("Approve the information security policy", "اعتماد سياسة أمن المعلومات", "CISO", "CEO", "Legal, Risk Manager", "All staff"),
		("Maintain the risk register", "تحديث سجل المخاطر", "Risk Manager", "CISO", "Asset owners", "Audit Committee"),
		("Approve risk acceptance", "اعتماد قبول المخاطر", "Risk Manager", "CEO", "CISO", "Audit Committee"),
		("Implement and operate controls", "تطبيق الضوابط وتشغيلها", "Control owners", "CISO", "IT Operations", "Risk Manager"),
		("Collect and review evidence", "جمع الأدلة ومراجعتها", "Control owners, GRC Analyst", "GRC Manager", "Internal Audit", "CISO"),
		("Manage third-party risk", "إدارة مخاطر الأطراف الثالثة", "Procurement, GRC Analyst", "CISO", "Legal", "Business owners"),
		("Report incidents to regulators", "إبلاغ الجهات الرقابية بالحوادث", "CISO", "CEO", "Legal, DPO", "Board"),
		("Independent assurance", "التأكيد المستقل", "Internal Audit", "Chief Audit Executive", "CISO", "Audit Committee"),
	],
}


def seed_journeys():
	for j in JOURNEYS:
		if frappe.db.exists("GRC Journey Template", j["template_name"]):
			continue
		fw = j.get("framework") if j.get("framework") and frappe.db.exists("GRC Framework", j["framework"]) else None
		doc = frappe.get_doc(dict({k: v for k, v in j.items() if k != "steps"}, doctype="GRC Journey Template", framework=fw, enabled=1))
		for ph, t, ta, rt, tgt, g, ga, opt in j["steps"]:
			doc.append("steps", {"phase": ph, "step_title": t, "step_title_ar": ta, "route_type": rt, "route_target": tgt,
				"guidance": g, "guidance_ar": ga, "optional": opt})
		doc.insert(ignore_permissions=True)


def seed_raci():
	if frappe.db.count("GRC Responsibility Matrix"):
		return
	d = frappe.get_doc({k: v for k, v in RACI_EXAMPLE.items() if k != "activities"} | {"doctype": "GRC Responsibility Matrix"})
	for a, aa, r, acc, c, i in RACI_EXAMPLE["activities"]:
		d.append("activities", {"activity": a, "activity_ar": aa, "responsible": r, "accountable": acc, "consulted": c, "informed": i})
	d.insert(ignore_permissions=True)


def seed_attack():
	from alphax_grc_suite.api.threat_intel import ATTACK_FILE, load_catalog

	with open(ATTACK_FILE, encoding="utf-8") as f:
		cat = json.load(f)
	if frappe.db.count("GRC ATTACK Technique") >= len(cat["techniques"]):
		return
	load_catalog(cat)


def seed_v26():
	seed_journeys()
	seed_raci()
	seed_attack()
