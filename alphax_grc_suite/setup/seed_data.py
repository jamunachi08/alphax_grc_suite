"""Seed catalogs for AlphaX GRC Suite.

Framework catalogs carry structure (references and titles) plus AlphaX
summaries written for this product. Licensed standard text (ISO) and full
NCA control statements are not redistributed: load them from the official
documents with GRC Framework -> Import Requirements.
"""

ROLES = ["GRC Manager", "GRC Analyst", "GRC Viewer", "Risk Owner", "Control Owner",
	"Internal Auditor", "Data Protection Officer"]

LIKELIHOOD = [
	(1, "Rare", "نادر", "Less than once in 5 years"),
	(2, "Unlikely", "غير محتمل", "Once in 2-5 years"),
	(3, "Possible", "محتمل", "Once in 1-2 years"),
	(4, "Likely", "مرجح", "Several times a year"),
	(5, "Almost Certain", "شبه مؤكد", "Monthly or more often"),
]

IMPACT = [
	(1, "Insignificant", "ضئيل", "< SAR 50k", "Minutes of disruption", "No regulatory interest", "No external awareness"),
	(2, "Minor", "طفيف", "SAR 50k-250k", "Hours of disruption to a non-critical service", "Routine regulator query", "Local, short-lived"),
	(3, "Moderate", "متوسط", "SAR 250k-1M", "Up to 1 day on a critical service", "Formal regulator inquiry", "National media for a day"),
	(4, "Major", "كبير", "SAR 1M-5M", "1-3 days on a critical service", "Penalty or sanction likely", "Sustained national coverage"),
	(5, "Severe", "جسيم", "> SAR 5M", "More than 3 days or loss of key data", "Licence at risk / criminal exposure", "Lasting loss of trust"),
]

RISK_CATEGORIES = [
	("Cybersecurity", "الأمن السيبراني"), ("Data Privacy", "خصوصية البيانات"), ("Operational", "تشغيلية"),
	("Technology", "تقنية"), ("Third Party", "الأطراف الخارجية"), ("Regulatory & Compliance", "تنظيمية وامتثال"),
	("Financial", "مالية"), ("Fraud", "احتيال"), ("Strategic", "استراتيجية"), ("Business Continuity", "استمرارية الأعمال"),
	("AI & Model", "الذكاء الاصطناعي والنماذج"), ("People", "الموارد البشرية"),
]

CLASSIFICATIONS = [
	("Public", "عام", 1, 0, "May be released publicly; integrity still matters."),
	("Restricted", "مقيد", 2, 1, "Internal business use; share on a need-to-know basis."),
	("Secret", "سري", 3, 1, "Serious damage if disclosed; encryption and named access only."),
	("Top Secret", "سري للغاية", 4, 1, "Exceptional damage if disclosed; strongest controls, in-Kingdom only."),
]

# ── Frameworks ────────────────────────────────────────────────────────────
# requirement tuple: (ref_id, title, level, is_group, parent_ref, description, title_ar)

FRAMEWORKS = []

ISO_CLAUSES = [
	("Cl.4", "Context of the organisation", "Clause", 1, None, ""),
	("Cl.4.1", "Understanding the organisation and its context", "Clause", 0, "Cl.4", "Keep a living register of internal and external issues that affect the ISMS."),
	("Cl.4.2", "Needs and expectations of interested parties", "Clause", 0, "Cl.4", "List interested parties, their security requirements and which ones the ISMS will address."),
	("Cl.4.3", "Scope of the ISMS", "Clause", 0, "Cl.4", "Document the ISMS boundaries, interfaces and dependencies."),
	("Cl.4.4", "Information security management system", "Clause", 0, "Cl.4", "Establish, run and improve the ISMS and its processes."),
	("Cl.5", "Leadership", "Clause", 1, None, ""),
	("Cl.5.1", "Leadership and commitment", "Clause", 0, "Cl.5", "Top management shows ownership: resources, direction, integration into business processes."),
	("Cl.5.2", "Policy", "Clause", 0, "Cl.5", "An approved information security policy with objectives and commitments, communicated to staff."),
	("Cl.5.3", "Roles, responsibilities and authorities", "Clause", 0, "Cl.5", "Security responsibilities are assigned, communicated and reported on."),
	("Cl.6", "Planning", "Clause", 1, None, ""),
	("Cl.6.1.1", "Actions to address risks and opportunities", "Clause", 0, "Cl.6", "Plan how risks and opportunities to the ISMS outcomes are handled."),
	("Cl.6.1.2", "Information security risk assessment", "Clause", 0, "Cl.6", "A repeatable method with risk criteria, owners, analysis and evaluation."),
	("Cl.6.1.3", "Information security risk treatment", "Clause", 0, "Cl.6", "Choose treatments, compare with Annex A, produce the SoA and a treatment plan approved by risk owners."),
	("Cl.6.2", "Information security objectives and planning", "Clause", 0, "Cl.6", "Measurable objectives with owners, resources and timelines."),
	("Cl.6.3", "Planning of changes", "Clause", 0, "Cl.6", "Changes to the ISMS are planned and controlled."),
	("Cl.7", "Support", "Clause", 1, None, ""),
	("Cl.7.1", "Resources", "Clause", 0, "Cl.7", "Resources for the ISMS are identified and provided."),
	("Cl.7.2", "Competence", "Clause", 0, "Cl.7", "People doing ISMS work are competent and records prove it."),
	("Cl.7.3", "Awareness", "Clause", 0, "Cl.7", "Staff know the policy, their contribution and consequences of non-conformance."),
	("Cl.7.4", "Communication", "Clause", 0, "Cl.7", "What, when, with whom and how the ISMS communicates."),
	("Cl.7.5", "Documented information", "Clause", 0, "Cl.7", "Required documents and records are created, controlled and retained."),
	("Cl.8", "Operation", "Clause", 1, None, ""),
	("Cl.8.1", "Operational planning and control", "Clause", 0, "Cl.8", "Processes run as planned, including outsourced ones."),
	("Cl.8.2", "Information security risk assessment (operation)", "Clause", 0, "Cl.8", "Risk assessments are performed at planned intervals and on significant change."),
	("Cl.8.3", "Information security risk treatment (operation)", "Clause", 0, "Cl.8", "The treatment plan is implemented and results retained."),
	("Cl.9", "Performance evaluation", "Clause", 1, None, ""),
	("Cl.9.1", "Monitoring, measurement, analysis and evaluation", "Clause", 0, "Cl.9", "Decide what is measured, how and when, and evaluate the results."),
	("Cl.9.2", "Internal audit", "Clause", 0, "Cl.9", "An audit programme with objective auditors and reported results."),
	("Cl.9.3", "Management review", "Clause", 0, "Cl.9", "Top management reviews the ISMS with defined inputs and records decisions."),
	("Cl.10", "Improvement", "Clause", 1, None, ""),
	("Cl.10.1", "Continual improvement", "Clause", 0, "Cl.10", "The ISMS is improved continually."),
	("Cl.10.2", "Nonconformity and corrective action", "Clause", 0, "Cl.10", "React to nonconformities, find root causes, fix and check effectiveness."),
]

ISO_ANNEX = {
	"A.5": ("Organisational controls", [
		"Policies for information security", "Information security roles and responsibilities", "Segregation of duties",
		"Management responsibilities", "Contact with authorities", "Contact with special interest groups", "Threat intelligence",
		"Information security in project management", "Inventory of information and other associated assets",
		"Acceptable use of information and other associated assets", "Return of assets", "Classification of information",
		"Labelling of information", "Information transfer", "Access control", "Identity management", "Authentication information",
		"Access rights", "Information security in supplier relationships", "Addressing information security within supplier agreements",
		"Managing information security in the ICT supply chain", "Monitoring, review and change management of supplier services",
		"Information security for use of cloud services", "Information security incident management planning and preparation",
		"Assessment and decision on information security events", "Response to information security incidents",
		"Learning from information security incidents", "Collection of evidence", "Information security during disruption",
		"ICT readiness for business continuity", "Legal, statutory, regulatory and contractual requirements",
		"Intellectual property rights", "Protection of records", "Privacy and protection of PII",
		"Independent review of information security", "Compliance with policies, rules and standards for information security",
		"Documented operating procedures"]),
	"A.6": ("People controls", [
		"Screening", "Terms and conditions of employment", "Information security awareness, education and training",
		"Disciplinary process", "Responsibilities after termination or change of employment",
		"Confidentiality or non-disclosure agreements", "Remote working", "Information security event reporting"]),
	"A.7": ("Physical controls", [
		"Physical security perimeters", "Physical entry", "Securing offices, rooms and facilities", "Physical security monitoring",
		"Protecting against physical and environmental threats", "Working in secure areas", "Clear desk and clear screen",
		"Equipment siting and protection", "Security of assets off-premises", "Storage media", "Supporting utilities",
		"Cabling security", "Equipment maintenance", "Secure disposal or re-use of equipment"]),
	"A.8": ("Technological controls", [
		"User endpoint devices", "Privileged access rights", "Information access restriction", "Access to source code",
		"Secure authentication", "Capacity management", "Protection against malware", "Management of technical vulnerabilities",
		"Configuration management", "Information deletion", "Data masking", "Data leakage prevention", "Information backup",
		"Redundancy of information processing facilities", "Logging", "Monitoring activities", "Clock synchronisation",
		"Use of privileged utility programs", "Installation of software on operational systems", "Networks security",
		"Security of network services", "Segregation of networks", "Web filtering", "Use of cryptography",
		"Secure development life cycle", "Application security requirements",
		"Secure system architecture and engineering principles", "Secure coding",
		"Security testing in development and acceptance", "Outsourced development",
		"Separation of development, test and production environments", "Change management", "Test information",
		"Protection of information systems during audit testing"]),
}


def _iso():
	reqs = [(r, t, lvl, g, p, d, None) for r, t, lvl, g, p, d in ISO_CLAUSES]
	for theme, (title, controls) in ISO_ANNEX.items():
		reqs.append((theme, title, "Domain", 1, None, "", None))
		for i, name in enumerate(controls, start=1):
			reqs.append((f"{theme}.{i}", name, "Control", 0, theme, "", None))
	return reqs


FRAMEWORKS.append({
	"framework_code": "ISO-27001-2022", "title": "ISO/IEC 27001:2022 Information Security Management Systems",
	"title_ar": "الأيزو 27001:2022 أنظمة إدارة أمن المعلومات", "version": "2022", "issuer": "ISO/IEC",
	"jurisdiction": "International", "applies_to": "Any organisation seeking ISMS certification.",
	"source_note": "Clause and Annex A references and titles only; requirement wording is © ISO and must be licensed. Clause summaries are AlphaX paraphrases.",
	"requirements": _iso(),
})

ECC = [
	("1", "Cybersecurity Governance", "حوكمة الأمن السيبراني", [
		("1-1", "Cybersecurity Strategy", "استراتيجية الأمن السيبراني", "A board-approved cybersecurity strategy and roadmap aligned to the entity's objectives and the national strategy."),
		("1-2", "Cybersecurity Management", "إدارة الأمن السيبراني", "An independent cybersecurity function led by a full-time qualified Saudi head, with a supervisory committee."),
		("1-3", "Cybersecurity Policies and Procedures", "سياسات وإجراءات الأمن السيبراني", "Documented, approved, communicated and periodically reviewed policies and procedures."),
		("1-4", "Cybersecurity Roles and Responsibilities", "أدوار ومسؤوليات الأمن السيبراني", "Defined and approved cybersecurity roles, including segregation of duties."),
		("1-5", "Cybersecurity Risk Management", "إدارة مخاطر الأمن السيبراني", "A risk methodology applied at defined intervals and before major changes."),
		("1-6", "Cybersecurity in Information and Technology Project Management", "الأمن السيبراني ضمن إدارة المشاريع المعلوماتية والتقنية", "Security requirements built into projects, change and software development."),
		("1-7", "Compliance with Cybersecurity Standards, Laws and Regulations", "الالتزام بتشريعات وتنظيمات ومعايير الأمن السيبراني", "Track and meet national and sector cybersecurity obligations."),
		("1-8", "Periodical Cybersecurity Review and Audit", "المراجعة والتدقيق الدوري للأمن السيبراني", "Independent periodic review of control implementation with documented results."),
		("1-9", "Cybersecurity in Human Resources", "الأمن السيبراني المتعلق بالموارد البشرية", "Security across hiring, employment and termination, including screening and access revocation."),
		("1-10", "Cybersecurity Awareness and Training Program", "برنامج التوعية والتدريب بالأمن السيبراني", "Ongoing awareness for all staff and specialised training for key roles."),
	]),
	("2", "Cybersecurity Defense", "تعزيز الأمن السيبراني", [
		("2-1", "Asset Management", "إدارة الأصول", "Accurate inventory of information and technology assets with owners and classification."),
		("2-2", "Identity and Access Management", "إدارة هويات الدخول والصلاحيات", "Least privilege, MFA for remote and privileged access, and periodic access reviews."),
		("2-3", "Information System and Processing Facilities Protection", "حماية الأنظمة وأجهزة معالجة المعلومات", "Hardening, malware protection, patching and secure configuration of systems."),
		("2-4", "Email Protection", "حماية البريد الإلكتروني", "Filtering, anti-phishing, authentication (SPF/DKIM/DMARC) and MFA for webmail."),
		("2-5", "Networks Security Management", "إدارة أمن الشبكات", "Segmentation, perimeter protection, secure remote access and wireless security."),
		("2-6", "Mobile Devices Security", "أمن الأجهزة المحمولة", "Management and protection of mobile and BYOD devices that access entity data."),
		("2-7", "Data and Information Protection", "حماية البيانات والمعلومات", "Protection of data according to its classification and applicable laws."),
		("2-8", "Cryptography", "التشفير", "Approved cryptographic standards and key management in line with national requirements."),
		("2-9", "Backup and Recovery Management", "إدارة النسخ الاحتياطية", "Scheduled backups with protected storage and periodic restore tests."),
		("2-10", "Vulnerabilities Management", "إدارة الثغرات", "Regular scanning, risk-based remediation timelines and tracking."),
		("2-11", "Penetration Testing", "اختبار الاختراق", "Periodic penetration testing of internet-facing and critical systems."),
		("2-12", "Cybersecurity Event Logs and Monitoring Management", "إدارة سجلات الأحداث ومراقبة الأمن السيبراني", "Centralised logging, retention and continuous security monitoring."),
		("2-13", "Cybersecurity Incident and Threat Management", "إدارة حوادث وتهديدات الأمن السيبراني", "Incident response plans, NCA reporting and use of threat intelligence."),
		("2-14", "Physical Security", "الأمن المادي", "Protection of facilities and equipment against unauthorised physical access."),
		("2-15", "Web Application Security", "حماية تطبيقات الويب", "Secure design, WAF, secure coding and testing of web applications."),
	]),
	("3", "Cybersecurity Resilience", "صمود الأمن السيبراني", [
		("3-1", "Cybersecurity Resilience Aspects of Business Continuity Management", "جوانب صمود الأمن السيبراني في إدارة استمرارية الأعمال", "Cybersecurity built into BCM, DR plans and their periodic testing."),
	]),
	("4", "Third-Party and Cloud Computing Cybersecurity", "الأمن السيبراني المتعلق بالأطراف الخارجية والحوسبة السحابية", [
		("4-1", "Third-Party Cybersecurity", "الأمن السيبراني المتعلق بالأطراف الخارجية", "Security requirements in contracts, due diligence and outsourcing controls."),
		("4-2", "Cloud Computing and Hosting Cybersecurity", "الأمن السيبراني المتعلق بالحوسبة السحابية والاستضافة", "Secure use of cloud and hosting with data location inside the Kingdom where required."),
	]),
]


def _ecc():
	out = []
	for d, title, ar, subs in ECC:
		out.append((d, title, "Domain", 1, None, "", ar))
		for ref, t, tar, desc in subs:
			out.append((ref, t, "Subdomain", 0, d, desc, tar))
	return out


FRAMEWORKS.append({
	"framework_code": "NCA-ECC-2", "title": "NCA Essential Cybersecurity Controls (ECC-2:2024)",
	"title_ar": "الضوابط الأساسية للأمن السيبراني (ECC-2:2024)", "version": "2:2024", "issuer": "National Cybersecurity Authority (NCA)",
	"jurisdiction": "Saudi Arabia",
	"applies_to": "Mandatory for government entities, their subsidiaries and private CNI operators; recommended for others.",
	"source_note": "Seeded at domain/subdomain level with AlphaX summaries. Import the 108 main controls and subcontrols from the official NCA document (Arabic or English) via Import Requirements.",
	"requirements": _ecc(),
})

CSF = [
	("GV", "Govern", [("GV.OC", "Organizational Context"), ("GV.RM", "Risk Management Strategy"),
		("GV.RR", "Roles, Responsibilities, and Authorities"), ("GV.PO", "Policy"), ("GV.OV", "Oversight"),
		("GV.SC", "Cybersecurity Supply Chain Risk Management")]),
	("ID", "Identify", [("ID.AM", "Asset Management"), ("ID.RA", "Risk Assessment"), ("ID.IM", "Improvement")]),
	("PR", "Protect", [("PR.AA", "Identity Management, Authentication, and Access Control"), ("PR.AT", "Awareness and Training"),
		("PR.DS", "Data Security"), ("PR.PS", "Platform Security"), ("PR.IR", "Technology Infrastructure Resilience")]),
	("DE", "Detect", [("DE.CM", "Continuous Monitoring"), ("DE.AE", "Adverse Event Analysis")]),
	("RS", "Respond", [("RS.MA", "Incident Management"), ("RS.AN", "Incident Analysis"),
		("RS.CO", "Incident Response Reporting and Communication"), ("RS.MI", "Incident Mitigation")]),
	("RC", "Recover", [("RC.RP", "Incident Recovery Plan Execution"), ("RC.CO", "Incident Recovery Communication")]),
]


def _csf():
	out = []
	for f, title, cats in CSF:
		out.append((f, title, "Domain", 1, None, "", None))
		for ref, t in cats:
			out.append((ref, t, "Category", 0, f, "", None))
	return out


FRAMEWORKS.append({
	"framework_code": "NIST-CSF-2.0", "title": "NIST Cybersecurity Framework 2.0", "title_ar": "إطار الأمن السيبراني NIST 2.0",
	"version": "2.0", "issuer": "NIST", "jurisdiction": "International (US origin)",
	"applies_to": "Voluntary; widely used as a common language for cross-mapping.",
	"source_note": "Functions and categories. Subcategories can be imported from the NIST reference tool.",
	"requirements": _csf(),
})

PDPL = [
	("PDPL-01", "Lawful basis for every processing activity", "Each processing activity relies on consent or another basis the Law permits, recorded before processing starts.", "الأساس النظامي للمعالجة"),
	("PDPL-02", "Purpose limitation and data minimisation", "Collect only what the stated purpose needs and do not reuse it for incompatible purposes.", "تحديد الغرض وتقليل البيانات"),
	("PDPL-03", "Privacy notice at collection", "Tell data subjects who you are, why you collect, the legal basis, recipients and their rights.", "سياسة الخصوصية عند الجمع"),
	("PDPL-04", "Data subject rights", "Handle requests to be informed, access, obtain a copy, correct and destroy data within the regulatory deadline.", "حقوق صاحب البيانات"),
	("PDPL-05", "Records of processing activities", "Keep a register of processing activities and make it available to SDAIA on request.", "سجل أنشطة المعالجة"),
	("PDPL-06", "Controller registration", "Register on SDAIA's National Data Governance Platform where the regulations require it.", "تسجيل جهة التحكم"),
	("PDPL-07", "Data protection officer", "Appoint a personal data protection officer where processing is large-scale, sensitive or continuous monitoring.", "مسؤول حماية البيانات الشخصية"),
	("PDPL-08", "Impact assessment", "Assess the impact of high-risk processing before it starts and record mitigations.", "تقييم الأثر"),
	("PDPL-09", "Security of processing", "Apply organisational, administrative and technical measures proportionate to the risk.", "أمن المعالجة"),
	("PDPL-10", "Breach notification", "Notify SDAIA within 72 hours of becoming aware of a qualifying breach and inform affected individuals where harm is likely.", "الإبلاغ عن التسرب"),
	("PDPL-11", "Processors", "Use processors that give sufficient guarantees and bind them by contract.", "جهات المعالجة"),
	("PDPL-12", "Cross-border transfers", "Transfer outside the Kingdom only through an adequacy decision, approved safeguards or a permitted exception.", "النقل خارج المملكة"),
	("PDPL-13", "Sensitive personal data", "Apply stricter conditions and safeguards to sensitive data, including health, genetic and credit data.", "البيانات الحساسة"),
	("PDPL-14", "Retention and destruction", "Destroy or anonymise data once the purpose ends unless a law requires retention.", "الاحتفاظ والإتلاف"),
	("PDPL-15", "Direct marketing", "Obtain consent for marketing communications and give a simple way to opt out.", "التسويق المباشر"),
	("PDPL-16", "Accuracy", "Keep personal data accurate, complete and up to date before using or disclosing it.", "دقة البيانات"),
	("PDPL-17", "Disclosure restrictions", "Disclose personal data only in the cases the Law allows.", "قيود الإفصاح"),
]

FRAMEWORKS.append({
	"framework_code": "KSA-PDPL", "title": "Saudi Personal Data Protection Law (PDPL) — key obligations",
	"title_ar": "نظام حماية البيانات الشخصية — الالتزامات الرئيسة", "version": "2023 (enforced 14 Sep 2024)",
	"issuer": "Saudi Data & AI Authority (SDAIA)", "jurisdiction": "Saudi Arabia",
	"applies_to": "Any processing of personal data of individuals in the Kingdom, including by entities outside it.",
	"source_note": "AlphaX obligation summaries for operational tracking; confirm wording and thresholds against the Law and its Implementing Regulations.",
	"requirements": [(r, t, "Obligation", 0, None, d, ar) for r, t, d, ar in PDPL],
})

# ── Control library ───────────────────────────────────────────────────────
# (code, title, domain, type, nature, frequency, key, CIA, objective, activity, {fw: [refs]})
I, E, N, P = "ISO-27001-2022", "NCA-ECC-2", "NIST-CSF-2.0", "KSA-PDPL"
CONTROLS = [
	("AXC-GOV-01", "Information security policy framework", "Governance", "Directive", "Manual", "Annually", 1, "CIA",
		"Set direction for security through approved policies.",
		"Maintain an approved security policy set; review annually and on major change; publish and collect staff acknowledgement.",
		{I: ["A.5.1", "Cl.5.2"], E: ["1-3"], N: ["GV.PO"]}),
	("AXC-GOV-02", "Security organisation, roles and steering committee", "Governance", "Directive", "Manual", "Quarterly", 1, "CIA",
		"Make security accountable at management level.",
		"Appoint a head of cybersecurity, define RACI for security roles and hold a quarterly steering committee with minutes.",
		{I: ["A.5.2", "A.5.4", "Cl.5.1", "Cl.5.3", "Cl.7.1", "Cl.7.4"], E: ["1-2", "1-4"], N: ["GV.RR"]}),
	("AXC-GOV-03", "Segregation of duties in ERP transactions", "Governance", "Preventive", "Automated", "Continuous", 1, "I",
		"Stop one person from initiating and approving the same transaction.",
		"Configure approval workflows so creators cannot submit their own POs, payments and journals; monitor exceptions daily.",
		{I: ["A.5.3"], E: ["1-4", "2-2"], N: ["PR.AA"]}),
	("AXC-GOV-04", "Cybersecurity strategy and roadmap", "Governance", "Directive", "Manual", "Annually", 0, "CIA",
		"Align security investment with business objectives.",
		"Approve a multi-year strategy and yearly roadmap; report progress to management.",
		{I: ["Cl.6.2", "Cl.4.1", "Cl.4.3", "Cl.4.4"], E: ["1-1"], N: ["GV.OC"]}),
	("AXC-GOV-05", "Legal and regulatory obligations register", "Governance", "Directive", "Manual", "Semi-Annually", 0, "CIA",
		"Know and meet every security and privacy obligation.",
		"Maintain a register of laws, regulations and contracts (NCA, SDAIA, SAMA, CST, CMA) with owners and status.",
		{I: ["A.5.31", "A.5.32", "Cl.4.2"], E: ["1-7"], N: ["GV.OC"]}),
	("AXC-GOV-06", "Independent review and internal audit", "Governance", "Detective", "Manual", "Annually", 1, "CIA",
		"Give management independent assurance on controls.",
		"Run a risk-based annual audit plan; auditors are independent of the area audited; report findings to management.",
		{I: ["A.5.35", "Cl.9.2", "Cl.10.2", "A.8.34"], E: ["1-8"], N: ["GV.OV"]}),
	("AXC-GOV-07", "Management review of the security programme", "Governance", "Directive", "Manual", "Annually", 1, "CIA",
		"Let top management steer the programme with facts.",
		"Hold a management review with the standard inputs (risks, audits, incidents, KPIs) and record decisions and actions.",
		{I: ["Cl.9.3", "Cl.10.1"], E: ["1-2"], N: ["GV.OV"]}),
	("AXC-GOV-08", "Policy compliance monitoring", "Governance", "Detective", "Automated", "Monthly", 0, "CIA",
		"Detect policies that are out of date or not followed.",
		"Track policy review dates and acknowledgement rates; escalate overdue reviews monthly.",
		{I: ["A.5.36", "A.5.37", "Cl.9.1"], E: ["1-3", "1-7"], N: ["GV.OV"]}),
	("AXC-GOV-09", "Evidence and records management", "Governance", "Directive", "Manual", "Quarterly", 0, "I",
		"Keep proof that controls operate.",
		"Store evidence centrally with owner, validity date and integrity hash; refresh before expiry.",
		{I: ["A.5.33", "Cl.7.5"], E: ["1-8"], N: ["GV.OV"]}),
	("AXC-RSK-01", "Risk assessment methodology and register", "Risk", "Directive", "Manual", "Semi-Annually", 1, "CIA",
		"Identify and rate security risks consistently.",
		"Use the approved 5x5 method; keep the register current; reassess on major change.",
		{I: ["Cl.6.1.1", "Cl.6.1.2", "Cl.8.2"], E: ["1-5"], N: ["GV.RM", "ID.RA"]}),
	("AXC-RSK-02", "Risk treatment and formal acceptance", "Risk", "Directive", "Manual", "Quarterly", 1, "CIA",
		"Bring risks within appetite or accept them knowingly.",
		"Every risk above appetite has a treatment plan or an approved, time-limited acceptance.",
		{I: ["Cl.6.1.3", "Cl.8.3"], E: ["1-5"], N: ["GV.RM"]}),
	("AXC-RSK-03", "Security in projects and change management", "Risk", "Preventive", "Manual", "Event-Driven", 0, "CIA",
		"Prevent new weaknesses from changes and projects.",
		"Security review at project gates; changes are risk-assessed, approved, tested and reversible.",
		{I: ["A.5.8", "A.8.32", "Cl.6.3", "Cl.8.1"], E: ["1-6"], N: ["PR.PS", "ID.IM"]}),
	("AXC-RSK-04", "Periodic risk review", "Risk", "Detective", "Automated", "Monthly", 0, "CIA",
		"Keep risk ratings current.",
		"Risk owners review each risk by its review date; overdue reviews are escalated.",
		{I: ["Cl.8.2"], E: ["1-5"], N: ["ID.RA"]}),
	("AXC-HR-01", "Screening, contracts and confidentiality", "People", "Preventive", "Manual", "Event-Driven", 0, "C",
		"Hire trustworthy people bound to security duties.",
		"Background checks proportional to role; contracts and NDAs include security responsibilities.",
		{I: ["A.6.1", "A.6.2", "A.6.4", "A.6.6"], E: ["1-9"], N: ["GV.RR"]}),
	("AXC-HR-02", "Security awareness and training", "People", "Preventive", "Manual", "Annually", 1, "CIA",
		"Make every employee a line of defence.",
		"Annual awareness for all staff, phishing simulations and role-based training for privileged users.",
		{I: ["A.6.3", "Cl.7.2", "Cl.7.3"], E: ["1-10"], N: ["PR.AT"]}),
	("AXC-HR-03", "Leaver and mover access removal", "People", "Preventive", "Automated", "Daily", 1, "C",
		"Remove access as soon as employment ends or changes.",
		"HR triggers deprovisioning on the last working day; daily check for leavers with active accounts.",
		{I: ["A.6.5", "A.5.11", "A.5.18"], E: ["1-9", "2-2"], N: ["PR.AA"]}),
	("AXC-AST-01", "Asset inventory and ownership", "Asset", "Directive", "Manual", "Quarterly", 1, "CIA",
		"Know what must be protected and who owns it.",
		"Maintain the asset register with owner, classification, hosting and CIA ratings; reconcile quarterly.",
		{I: ["A.5.9", "A.5.10", "A.5.11"], E: ["2-1"], N: ["ID.AM"]}),
	("AXC-AST-02", "Classification, labelling and residency", "Asset", "Preventive", "IT-Dependent Manual", "Monthly", 1, "C",
		"Protect data according to its sensitivity and location rules.",
		"Classify data (Public/Restricted/Secret/Top Secret); label it; keep Restricted and above inside the Kingdom.",
		{I: ["A.5.12", "A.5.13", "A.5.14"], E: ["2-7", "4-2"], N: ["ID.AM", "PR.DS"]}),
	("AXC-IAM-01", "User access provisioning and periodic review", "Identity & Access", "Preventive", "IT-Dependent Manual", "Quarterly", 1, "C",
		"Give only approved, needed access and remove what is not used.",
		"Access requests approved by owners; quarterly user access review; dormant accounts disabled after 90 days.",
		{I: ["A.5.15", "A.5.16", "A.5.18", "A.8.3"], E: ["2-2"], N: ["PR.AA"]}),
	("AXC-IAM-02", "Privileged access management", "Identity & Access", "Preventive", "IT-Dependent Manual", "Monthly", 1, "CIA",
		"Limit and watch the accounts that can change everything.",
		"Minimal admin accounts, separate from daily accounts, with MFA and monthly review of holders.",
		{I: ["A.8.2", "A.8.18"], E: ["2-2"], N: ["PR.AA"]}),
	("AXC-IAM-03", "Strong authentication and session control", "Identity & Access", "Preventive", "Automated", "Continuous", 1, "C",
		"Stop account takeover.",
		"MFA for remote, privileged and internet-facing access; strong password policy; idle sessions expire.",
		{I: ["A.5.17", "A.8.5"], E: ["2-2"], N: ["PR.AA"]}),
	("AXC-OPS-01", "Endpoint protection and hardening", "Operations", "Preventive", "Automated", "Continuous", 0, "CIA",
		"Keep malware off user and server devices.",
		"EDR/anti-malware on all endpoints and servers, managed centrally; device encryption and MDM for mobiles.",
		{I: ["A.8.1", "A.8.7", "A.6.7"], E: ["2-3", "2-6"], N: ["PR.PS"]}),
	("AXC-OPS-02", "Secure configuration baseline", "Operations", "Preventive", "IT-Dependent Manual", "Quarterly", 0, "CIA",
		"Remove insecure defaults.",
		"Approved hardening baselines per platform; deviations are tracked; only authorised software is installed.",
		{I: ["A.8.9", "A.8.19"], E: ["2-3"], N: ["PR.PS"]}),
	("AXC-OPS-03", "Vulnerability and patch management", "Operations", "Corrective", "IT-Dependent Manual", "Monthly", 1, "CIA",
		"Close known weaknesses before attackers use them.",
		"Monthly authenticated scans; remediate by SLA (Critical 7, High 30, Medium 90 days); track exceptions.",
		{I: ["A.8.8"], E: ["2-10", "2-3"], N: ["ID.RA", "PR.PS"]}),
	("AXC-OPS-04", "Penetration testing", "Operations", "Detective", "Manual", "Annually", 0, "CIA",
		"Find exploitable weaknesses before attackers do.",
		"Annual external and internal penetration tests and before major releases; retest fixes.",
		{I: ["A.8.29"], E: ["2-11"], N: ["ID.RA"]}),
	("AXC-OPS-05", "Security logging and monitoring", "Operations", "Detective", "Automated", "Continuous", 1, "CIA",
		"Detect attacks and misuse quickly.",
		"Centralise logs with synchronised time; retain at least 12 months; monitor alerts around the clock.",
		{I: ["A.8.15", "A.8.16", "A.8.17"], E: ["2-12"], N: ["DE.CM", "DE.AE"]}),
	("AXC-OPS-06", "Backup and restore testing", "Operations", "Corrective", "Automated", "Daily", 1, "A",
		"Recover data after loss, corruption or ransomware.",
		"Daily backups with an offline or immutable copy; restore test each quarter against RPO/RTO.",
		{I: ["A.8.13"], E: ["2-9"], N: ["PR.DS", "RC.RP"]}),
	("AXC-NET-01", "Network security and segmentation", "Network", "Preventive", "IT-Dependent Manual", "Quarterly", 0, "CIA",
		"Contain attackers and protect network services.",
		"Segment networks by trust level; firewall rules reviewed quarterly; secure remote access and web filtering.",
		{I: ["A.8.20", "A.8.21", "A.8.22", "A.8.23"], E: ["2-5"], N: ["PR.IR"]}),
	("AXC-NET-02", "Email security", "Network", "Preventive", "Automated", "Continuous", 0, "C",
		"Block phishing and spoofing.",
		"Email filtering and sandboxing; SPF, DKIM and DMARC enforced; MFA on webmail.",
		{I: ["A.5.14", "A.8.23"], E: ["2-4"], N: ["PR.PS", "DE.CM"]}),
	("AXC-DAT-01", "Cryptography and key management", "Data", "Preventive", "IT-Dependent Manual", "Annually", 0, "CI",
		"Keep data unreadable to unauthorised parties.",
		"Encrypt data in transit and at rest with approved algorithms; manage keys through their life cycle.",
		{I: ["A.8.24"], E: ["2-8"], N: ["PR.DS"], P: ["PDPL-09"]}),
	("AXC-DAT-02", "Data protection, masking and leakage prevention", "Data", "Preventive", "Automated", "Continuous", 1, "C",
		"Prevent unauthorised disclosure of sensitive data.",
		"Mask personal data in non-production; DLP on email, web and endpoints; secure deletion when no longer needed.",
		{I: ["A.8.10", "A.8.11", "A.8.12", "A.8.33"], E: ["2-7"], N: ["PR.DS"], P: ["PDPL-09", "PDPL-13"]}),
	("AXC-DAT-03", "Secure development life cycle", "Data", "Preventive", "Manual", "Event-Driven", 0, "CIA",
		"Build security into software.",
		"Security requirements, secure coding standard, code review, SAST/DAST and separated environments.",
		{I: ["A.8.4", "A.8.25", "A.8.26", "A.8.27", "A.8.28", "A.8.30", "A.8.31"], E: ["2-15", "1-6"], N: ["PR.PS"]}),
	("AXC-INC-01", "Incident response and regulator notification", "Incident", "Corrective", "Manual", "Event-Driven", 1, "CIA",
		"Contain incidents fast and meet notification deadlines.",
		"Tested incident plan; events triaged and logged; NCA and SDAIA notifications within deadlines; lessons learned.",
		{I: ["A.5.24", "A.5.25", "A.5.26", "A.5.27", "A.5.28", "A.6.8", "A.5.5"], E: ["2-13"],
		 N: ["RS.MA", "RS.AN", "RS.CO", "RS.MI"], P: ["PDPL-10"]}),
	("AXC-INC-02", "Threat intelligence", "Incident", "Detective", "Manual", "Weekly", 0, "CIA",
		"Act on threats before they hit.",
		"Subscribe to NCA and sector feeds; assess relevance weekly; turn intelligence into detection or patching actions.",
		{I: ["A.5.7", "A.5.6"], E: ["2-13"], N: ["ID.RA"]}),
	("AXC-BCM-01", "Business continuity and ICT readiness", "Resilience", "Corrective", "Manual", "Annually", 1, "A",
		"Keep critical services running through disruption.",
		"BIA with RTO/RPO; continuity and DR plans covering cyber scenarios; annual exercise with improvement actions.",
		{I: ["A.5.29", "A.5.30", "A.8.14", "A.8.6"], E: ["3-1"], N: ["PR.IR", "RC.RP", "RC.CO"]}),
	("AXC-PHY-01", "Physical and environmental security", "Physical", "Preventive", "Manual", "Quarterly", 0, "CIA",
		"Protect facilities and equipment.",
		"Badge-controlled entry, CCTV, visitor logs, secure areas, environmental protection and secure disposal.",
		{I: ["A.7.1", "A.7.2", "A.7.3", "A.7.4", "A.7.5", "A.7.6", "A.7.7", "A.7.8", "A.7.9", "A.7.10", "A.7.11",
			"A.7.12", "A.7.13", "A.7.14"], E: ["2-14"], N: ["PR.AA"]}),
	("AXC-TPR-01", "Third-party security due diligence and contracts", "Third Party", "Preventive", "Manual", "Annually", 1, "CIA",
		"Make suppliers protect our data as we do.",
		"Tier suppliers by risk; assess before onboarding and periodically; security, audit and DPA clauses in contracts.",
		{I: ["A.5.19", "A.5.20", "A.5.21", "A.5.22"], E: ["4-1"], N: ["GV.SC"], P: ["PDPL-11"]}),
	("AXC-TPR-02", "Cloud security and data residency", "Third Party", "Preventive", "IT-Dependent Manual", "Semi-Annually", 1, "C",
		"Use cloud safely and lawfully.",
		"Approved cloud providers only; shared-responsibility mapped; regulated data hosted in the Kingdom.",
		{I: ["A.5.23"], E: ["4-2"], N: ["GV.SC", "PR.DS"], P: ["PDPL-12"]}),
	("AXC-PRV-01", "Privacy governance and records of processing", "Privacy", "Directive", "Manual", "Semi-Annually", 1, "C",
		"Process personal data lawfully and transparently.",
		"Maintain the RoPA with legal bases; privacy notices; DPO appointed where required; impact assessments for high-risk processing.",
		{I: ["A.5.34"], E: ["2-7"], N: ["GV.PO"], P: ["PDPL-01", "PDPL-02", "PDPL-03", "PDPL-05", "PDPL-06", "PDPL-07", "PDPL-08", "PDPL-16", "PDPL-17"]}),
	("AXC-PRV-02", "Data subject rights handling", "Privacy", "Corrective", "Manual", "Event-Driven", 0, "C",
		"Answer individuals' rights requests correctly and on time.",
		"Log every request, verify identity, respond within the deadline and keep a record of the response.",
		{I: ["A.5.34"], P: ["PDPL-04", "PDPL-15"]}),
	("AXC-PRV-03", "Retention and secure disposal", "Privacy", "Preventive", "Manual", "Annually", 0, "C",
		"Keep data no longer than needed.",
		"Retention schedule per record type; periodic disposal with certificates; secure wiping of media.",
		{I: ["A.5.33", "A.8.10", "A.7.14"], E: ["2-7"], P: ["PDPL-14"]}),
	("AXC-FIN-01", "Automated financial transaction monitoring", "Finance", "Detective", "Automated", "Daily", 1, "I",
		"Detect duplicate, back-dated and suspicious postings.",
		"Daily checks on duplicate supplier invoices, weekend journals, back-dated postings and supplier bank changes.",
		{I: ["A.8.16", "A.5.3"], N: ["DE.CM"]}),
]

# ── Automated checks ──────────────────────────────────────────────────────
# (code, method, control, frequency, severity, threshold)
CHECKS = [
	("CHK-IAM-DORMANT", "iam_dormant_users", "AXC-IAM-01", "Daily", "Medium", 0),
	("CHK-IAM-PRIV", "iam_privileged_users", "AXC-IAM-02", "Daily", "High", 0),
	("CHK-IAM-LEAVERS", "iam_leavers_enabled", "AXC-HR-03", "Daily", "High", 0),
	("CHK-IAM-PWD", "iam_password_policy", "AXC-IAM-03", "Daily", "High", 0),
	("CHK-IAM-2FA", "iam_two_factor", "AXC-IAM-03", "Daily", "High", 0),
	("CHK-IAM-SESSION", "iam_session_expiry", "AXC-IAM-03", "Weekly", "Low", 0),
	("CHK-SOD-PO", "sod_purchase_order", "AXC-GOV-03", "Daily", "Medium", 0),
	("CHK-SOD-PAY", "sod_payment_entry", "AXC-GOV-03", "Daily", "High", 0),
	("CHK-SOD-JE", "sod_journal_entry", "AXC-GOV-03", "Daily", "Medium", 0),
	("CHK-FIN-DUPINV", "fin_duplicate_supplier_invoice", "AXC-FIN-01", "Daily", "High", 0),
	("CHK-FIN-WEEKEND", "fin_weekend_journals", "AXC-FIN-01", "Daily", "Low", 5),
	("CHK-FIN-BANK", "fin_supplier_bank_changes", "AXC-FIN-01", "Daily", "High", 0),
	("CHK-FIN-BACKDATE", "fin_backdated_entries", "AXC-FIN-01", "Daily", "Medium", 0),
	("CHK-GRC-POLICY", "grc_policies_overdue", "AXC-GOV-08", "Weekly", "Medium", 0),
	("CHK-GRC-EVIDENCE", "grc_evidence_expired", "AXC-GOV-09", "Weekly", "Medium", 0),
	("CHK-GRC-RISKREV", "grc_risks_unreviewed", "AXC-RSK-04", "Weekly", "Low", 0),
	("CHK-GRC-RESIDENCY", "grc_residency", "AXC-AST-02", "Daily", "High", 0),
	("CHK-GRC-DPA", "grc_vendor_dpa", "AXC-TPR-01", "Weekly", "High", 0),
	("CHK-OPS-ERRORS", "grc_error_log_spike", "AXC-OPS-05", "Hourly", "Medium", 0),
]

THREATS = [
	("Phishing and credential theft", "Adversarial", "Cybercriminals", "التصيد وسرقة بيانات الدخول"),
	("Ransomware", "Adversarial", "Cybercriminals", "برمجيات الفدية"),
	("Business email compromise / payment fraud", "Adversarial", "Fraudsters", "اختراق البريد التجاري والاحتيال في المدفوعات"),
	("Exploitation of unpatched vulnerability", "Adversarial", "Opportunistic attackers", "استغلال ثغرة غير مرقعة"),
	("Brute-force or password spraying", "Adversarial", "Opportunistic attackers", "تخمين كلمات المرور"),
	("Malicious insider", "Adversarial", "Employees / contractors", "تهديد داخلي متعمد"),
	("Privilege misuse", "Adversarial", "Employees / administrators", "إساءة استخدام الصلاحيات"),
	("Supply-chain compromise of a supplier", "Adversarial", "Advanced attackers", "اختراق سلسلة الإمداد"),
	("Web application attack (injection, XSS)", "Adversarial", "Opportunistic attackers", "هجوم على تطبيقات الويب"),
	("Distributed denial of service", "Adversarial", "Hacktivists / criminals", "حجب الخدمة الموزع"),
	("Advanced persistent threat espionage", "Adversarial", "Nation-state actors", "تجسس التهديدات المتقدمة المستمرة"),
	("Data exfiltration", "Adversarial", "Insiders / attackers", "تسريب البيانات"),
	("Social engineering by phone or in person", "Adversarial", "Fraudsters", "الهندسة الاجتماعية"),
	("Prompt injection against AI assistants", "Adversarial", "Opportunistic attackers", "حقن الأوامر في المساعدات الذكية"),
	("Fraudulent supplier bank detail change", "Adversarial", "Fraudsters", "تغيير احتيالي لبيانات حساب المورد"),
	("Mis-sent or mishandled sensitive information", "Accidental", "Authorised users", "إرسال أو تداول خاطئ لمعلومات حساسة"),
	("Incorrect access rights assigned", "Accidental", "Administrators", "منح صلاحيات غير صحيحة"),
	("Misconfiguration of cloud or system", "Accidental", "Administrators", "خطأ في إعدادات السحابة أو النظام"),
	("Accidental deletion or corruption of data", "Accidental", "Authorised users", "حذف أو تلف البيانات عن طريق الخطأ"),
	("Loss or theft of a device", "Accidental", "Employees", "فقدان أو سرقة جهاز"),
	("Failed change or release", "Accidental", "IT staff", "فشل تغيير أو إصدار"),
	("Key person dependency or loss", "Structural", "Organisation", "الاعتماد على أشخاص رئيسيين"),
	("Hardware failure", "Structural", "Infrastructure", "عطل في العتاد"),
	("Software defect or end-of-support platform", "Structural", "Vendors", "عيب برمجي أو منصة منتهية الدعم"),
	("Telecommunications outage", "Structural", "Service providers", "انقطاع الاتصالات"),
	("Cloud provider outage", "Structural", "Service providers", "انقطاع مزود الخدمة السحابية"),
	("Capacity exhaustion", "Structural", "Infrastructure", "استنفاد السعة"),
	("Supplier insolvency or exit", "Structural", "Suppliers", "إفلاس المورد أو انسحابه"),
	("Power failure", "Environmental", "Utilities", "انقطاع الكهرباء"),
	("Fire", "Environmental", "Facility", "حريق"),
	("Flood or water leakage", "Environmental", "Facility / weather", "فيضان أو تسرب مياه"),
	("Extreme heat or cooling failure", "Environmental", "Facility / weather", "حرارة شديدة أو تعطل التبريد"),
	("Sandstorm affecting facilities", "Environmental", "Weather", "عاصفة رملية تؤثر على المرافق"),
	("Pandemic or mass staff absence", "Environmental", "Public health", "جائحة أو غياب جماعي للموظفين"),
	("Regulatory change", "Structural", "Regulators", "تغير تنظيمي"),
]

VENDOR_QUESTIONNAIRE = {
	"template_name": "AlphaX Third-Party Security & Privacy Questionnaire",
	"template_name_ar": "استبيان أمن وخصوصية الأطراف الخارجية",
	"questions": [
		("Governance", "Do you have an approved information security policy reviewed in the last 12 months?", 2, "Policy document and approval record"),
		("Governance", "Is there a named person accountable for information security?", 1, "Org chart / appointment letter"),
		("Governance", "Do you hold a current ISO 27001 certificate or SOC 2 report covering the services provided?", 3, "Certificate / report"),
		("Governance", "Do staff with access to our data complete security awareness training at least yearly?", 1, "Training records"),
		("Governance", "Are employees screened and bound by confidentiality agreements?", 1, "Screening policy, NDA template"),
		("Access", "Is multi-factor authentication enforced for all remote and administrative access?", 3, "MFA configuration"),
		("Access", "Are user access rights reviewed at least quarterly and removed promptly for leavers?", 2, "Access review records"),
		("Access", "Is privileged access limited, logged and reviewed?", 2, "PAM report"),
		("Data Protection", "Is our data encrypted in transit and at rest?", 3, "Encryption standard"),
		("Data Protection", "Will our data be stored and processed only inside the Kingdom of Saudi Arabia?", 3, "Hosting statement"),
		("Data Protection", "If personal data is processed, will you sign a data processing agreement with us?", 3, "DPA"),
		("Data Protection", "Do you use sub-processors, and will you notify us before adding new ones?", 2, "Sub-processor list"),
		("Data Protection", "Will you return or securely destroy our data at contract end and certify it?", 2, "Disposal procedure"),
		("Data Protection", "Is production data masked in non-production environments?", 1, "Masking procedure"),
		("Operations", "Do you scan for vulnerabilities monthly and fix critical issues within 7 days?", 3, "Scan reports, SLA"),
		("Operations", "Was an independent penetration test performed in the last 12 months?", 2, "Executive summary"),
		("Operations", "Are security logs centralised, monitored and retained for at least 12 months?", 2, "SIEM evidence"),
		("Operations", "Is endpoint protection (EDR/anti-malware) deployed on all systems?", 1, "EDR coverage report"),
		("Operations", "Are changes to production approved, tested and recorded?", 1, "Change records"),
		("Operations", "Is secure development practised (code review, security testing) for software you supply?", 2, "SDLC procedure"),
		("Incident", "Do you have a tested incident response plan?", 2, "Plan and test report"),
		("Incident", "Will you notify us of incidents affecting our data within 24 hours?", 3, "Contract clause"),
		("Incident", "Have you had a material security incident in the last 24 months? (Answer Yes if none occurred)", 1, "Statement"),
		("Continuity", "Do you have business continuity and disaster recovery plans tested in the last 12 months?", 2, "BCP/DR test report"),
		("Continuity", "Are backups taken daily with an offline or immutable copy?", 2, "Backup configuration"),
		("Continuity", "Can you meet our required recovery time objective for this service?", 2, "RTO statement"),
		("Compliance", "Are you registered with CST where you provide cloud services in the Kingdom?", 2, "CST registration"),
		("Compliance", "Do you comply with NCA ECC / CCC controls applicable to services you provide us?", 2, "Self-assessment"),
		("Compliance", "Do you accept a right-to-audit clause?", 1, "Contract clause"),
		("Compliance", "Do you carry cyber insurance?", 1, "Policy certificate"),
	],
}

POLICY_STARTERS = [
	("POL-ISP", "Information Security Policy", "سياسة أمن المعلومات", ["AXC-GOV-01", "AXC-GOV-02"]),
	("POL-ACC", "Access Control Policy", "سياسة التحكم في الوصول", ["AXC-IAM-01", "AXC-IAM-02", "AXC-IAM-03"]),
	("POL-AUP", "Acceptable Use Policy", "سياسة الاستخدام المقبول", ["AXC-AST-01"]),
	("POL-CLS", "Data Classification and Handling Policy", "سياسة تصنيف البيانات والتعامل معها", ["AXC-AST-02"]),
	("POL-INC", "Incident Response Policy", "سياسة الاستجابة للحوادث", ["AXC-INC-01"]),
	("POL-BCM", "Business Continuity Policy", "سياسة استمرارية الأعمال", ["AXC-BCM-01", "AXC-OPS-06"]),
	("POL-TPR", "Third-Party Security Policy", "سياسة أمن الأطراف الخارجية", ["AXC-TPR-01", "AXC-TPR-02"]),
	("POL-PRV", "Personal Data Protection Policy", "سياسة حماية البيانات الشخصية", ["AXC-PRV-01", "AXC-PRV-02", "AXC-PRV-03"]),
	("POL-CRY", "Cryptography Policy", "سياسة التشفير", ["AXC-DAT-01"]),
	("POL-VUL", "Vulnerability Management Standard", "معيار إدارة الثغرات", ["AXC-OPS-03", "AXC-OPS-04"]),
	("POL-RSK", "Risk Management Policy", "سياسة إدارة المخاطر", ["AXC-RSK-01", "AXC-RSK-02"]),
	("POL-AI", "Responsible AI Use Policy", "سياسة الاستخدام المسؤول للذكاء الاصطناعي", ["AXC-GOV-01"]),
]

# ── v1.1 ──────────────────────────────────────────────────────────────────
CATEGORY_APPETITE = {
	"Fraud": ("Zero", "No tolerance for fraud; every indicator is investigated."),
	"Regulatory & Compliance": ("Low", "We comply with NCA, SDAIA and sector regulators; deviations need formal approval."),
	"Data Privacy": ("Low", "Personal data incidents are unacceptable; strong preventive controls are expected."),
	"Cybersecurity": ("Low", "Low tolerance; strong preventive and detective controls are expected."),
	"Business Continuity": ("Low", "Critical services must recover within agreed RTOs."),
	"Third Party": ("Low", "Critical suppliers must meet our security and residency requirements."),
	"AI & Model": ("Low", "AI must be transparent, overseen by people and tested before release."),
	"Operational": ("Moderate", "Controlled operational errors are accepted where cost of prevention is excessive."),
	"Technology": ("Moderate", "Technology change risk is accepted with testing and rollback."),
	"Financial": ("Moderate", "Within approved budget variance."),
	"People": ("Moderate", "Key-person risks are managed through succession and documentation."),
	"Strategic": ("High", "Calculated risk is accepted to pursue growth and Vision 2030 opportunities."),
}

# (title, title_ar, frequency, days_from_install, control, framework, regulator)
OBLIGATIONS = [
	("Quarterly user access review", "مراجعة صلاحيات المستخدمين الربع سنوية", "Quarterly", 30, "AXC-IAM-01", None, "Internal"),
	("Quarterly backup restore test", "اختبار استعادة النسخ الاحتياطية الربع سنوي", "Quarterly", 45, "AXC-OPS-06", None, "Internal"),
	("Annual penetration test", "اختبار الاختراق السنوي", "Annually", 120, "AXC-OPS-04", None, "Internal"),
	("Annual business continuity / DR exercise", "تمرين استمرارية الأعمال السنوي", "Annually", 150, "AXC-BCM-01", None, "Internal"),
	("Annual review of the policy set", "المراجعة السنوية للسياسات", "Annually", 90, "AXC-GOV-01", None, "Internal"),
	("Annual risk assessment refresh", "تحديث تقييم المخاطر السنوي", "Annually", 60, "AXC-RSK-01", None, "Internal"),
	("Annual management review", "مراجعة الإدارة السنوية", "Annually", 180, "AXC-GOV-07", None, "Internal"),
	("Annual security awareness campaign", "حملة التوعية الأمنية السنوية", "Annually", 75, "AXC-HR-02", None, "Internal"),
	("Records of processing review", "مراجعة سجل أنشطة المعالجة", "Semi-Annually", 40, "AXC-PRV-01", "KSA-PDPL", "SDAIA"),
	("NCA ECC self-assessment (confirm cadence with NCA)", "التقييم الذاتي للضوابط الأساسية", "Annually", 200, "AXC-GOV-06", "NCA-ECC-2", "NCA"),
]

# ── v1.2: extra catalogs, controls and mappings ────────────────────────────
EXTRA_CATALOGS = ["iso-22301-2019", "iso-42001-2023", "eu-gdpr", "sama-csf-1.0"]
S2, Q, G, A = "SAMA-CSF-1.0", "ISO-22301-2019", "EU-GDPR", "ISO-42001-2023"

NEW_CONTROLS = [
	("AXC-BCM-02", "Business impact analysis and dependency mapping", "Resilience", "Directive", "Manual", "Annually", 1, "A",
		"Know which processes matter most and what they depend on.",
		"Run a BIA per critical process (MTPD, RTO, RPO, minimum resources); map supporting assets and suppliers; resolve dependency gaps.",
		{I: ["A.5.30"], E: ["3-1"], N: ["GV.OC"], Q: ["8.2.1", "8.2.2"]}),
	("AXC-AI-01", "AI inventory, risk classification and impact assessment", "AI Governance", "Directive", "Manual", "Semi-Annually", 1, "CIA",
		"Govern every AI system from proposal to retirement.",
		"Register each AI system with owner and purpose; classify its risk; assess impact on individuals and society before go-live; document resources and data.",
		{A: ["A.3.3", "A.4.2", "A.4.3", "A.4.4", "A.4.5", "A.4.6", "A.5.2", "A.5.3", "A.5.4", "A.5.5", "A.6.1.2", "A.6.1.3",
			"A.9.2", "A.9.3", "A.9.4"], P: ["PDPL-08"], G: ["Art-22"]}),
	("AXC-AI-02", "AI lifecycle evaluation, monitoring and transparency", "AI Governance", "Detective", "IT-Dependent Manual", "Quarterly", 1, "CIA",
		"Prove AI systems stay safe, accurate and explainable in use.",
		"Red-team and evaluate before release and after changes; log events; monitor drift; govern training data quality and provenance; inform users and report incidents.",
		{A: ["A.6.2.2", "A.6.2.3", "A.6.2.4", "A.6.2.5", "A.6.2.6", "A.6.2.7", "A.6.2.8", "A.7.2", "A.7.3", "A.7.4", "A.7.5",
			"A.7.6", "A.8.2", "A.8.3", "A.8.5", "A.10.4"]}),
]

EXTRA_MAPPINGS = {
	"AXC-GOV-01": {S2: ["3.1.3"], A: ["A.2.2", "A.2.3", "A.2.4"], Q: ["5.2"]},
	"AXC-GOV-02": {S2: ["3.1.1", "3.1.4"], A: ["A.3.2"], Q: ["5.1", "5.3", "7.1", "7.4"]},
	"AXC-GOV-04": {S2: ["3.1.2"], Q: ["4.1", "4.2", "6.2"]},
	"AXC-GOV-05": {S2: ["3.2.2", "3.2.3"], G: ["Art-82", "Art-83"]},
	"AXC-GOV-06": {S2: ["3.2.4", "3.2.5"], Q: ["9.2", "10.2"]},
	"AXC-GOV-07": {Q: ["9.3", "10.1"]},
	"AXC-GOV-08": {Q: ["9.1"]},
	"AXC-GOV-09": {Q: ["7.5"]},
	"AXC-RSK-01": {S2: ["3.2.1.0", "3.2.1.1", "3.2.1.2"], Q: ["6.1", "8.2.3"]},
	"AXC-RSK-02": {S2: ["3.2.1.3"]},
	"AXC-RSK-03": {S2: ["3.1.5", "3.3.7"], Q: ["6.3"]},
	"AXC-RSK-04": {S2: ["3.2.1.4"]},
	"AXC-HR-01": {S2: ["3.3.1"]},
	"AXC-HR-02": {S2: ["3.1.6", "3.1.7"], Q: ["7.2", "7.3"]},
	"AXC-HR-03": {S2: ["3.3.1"]},
	"AXC-AST-01": {S2: ["3.3.3"]},
	"AXC-IAM-01": {S2: ["3.3.5"]},
	"AXC-IAM-02": {S2: ["3.3.5"]},
	"AXC-IAM-03": {S2: ["3.3.5", "3.3.13"]},
	"AXC-OPS-01": {S2: ["3.3.8", "3.3.10"]},
	"AXC-OPS-02": {S2: ["3.3.8"]},
	"AXC-OPS-03": {S2: ["3.3.17"]},
	"AXC-OPS-05": {S2: ["3.3.14"]},
	"AXC-NET-01": {S2: ["3.3.4", "3.3.8"]},
	"AXC-DAT-01": {S2: ["3.3.9"], G: ["Art-32"]},
	"AXC-DAT-02": {G: ["Art-32"]},
	"AXC-DAT-03": {S2: ["3.3.4", "3.3.6"]},
	"AXC-INC-01": {S2: ["3.3.15"], G: ["Art-33", "Art-34"], A: ["A.8.4"], Q: ["8.4.2", "8.4.3"]},
	"AXC-INC-02": {S2: ["3.3.16"]},
	"AXC-BCM-01": {Q: ["4.3", "4.4", "8.1", "8.3.1", "8.3.2", "8.3.3", "8.3.4", "8.3.5", "8.4.1", "8.4.4", "8.4.5", "8.5", "8.6"]},
	"AXC-PHY-01": {S2: ["3.3.2"]},
	"AXC-TPR-01": {S2: ["3.4.1", "3.4.2"], G: ["Art-28"], A: ["A.10.2", "A.10.3"]},
	"AXC-TPR-02": {S2: ["3.4.3"], G: ["Art-44", "Art-45", "Art-46", "Art-49"]},
	"AXC-PRV-01": {G: ["Art-5", "Art-6", "Art-7", "Art-8", "Art-9", "Art-10", "Art-12", "Art-13", "Art-14", "Art-24", "Art-25",
		"Art-26", "Art-27", "Art-30", "Art-30(1)", "Art-30(2)", "Art-35", "Art-36", "Art-37", "Art-38", "Art-39", "Recital-39", "Recital-50"]},
	"AXC-PRV-02": {G: ["Art-15", "Art-16", "Art-17", "Art-18", "Art-19", "Art-20", "Art-21", "Art-77", "Recital-71"]},
	"AXC-PRV-03": {S2: ["3.3.11"]},
	"AXC-FIN-01": {S2: ["3.3.12"]},
}
CHECKS_V12 = [("CHK-BCM-GAPS", "bcm_dependency_gaps", "AXC-BCM-02", "Weekly", "High", 0)]

# ── v1.3 ──────────────────────────────────────────────────────────────────
ROLES_V13 = [("Trust Center Manager", 1), ("GRC External Auditor", 0), ("GRC Integration", 1)]

# SCF family-level ingest mappings (specific IDs first). Customers refine these per collector.
SCF_MAPPINGS = [
	("IAC-06", "AXC-IAM-03"), ("IAC-16", "AXC-IAM-02"), ("IAC-*", "AXC-IAM-01"), ("CRY-*", "AXC-DAT-01"),
	("VPM-*", "AXC-OPS-03"), ("MON-*", "AXC-OPS-05"), ("BCD-*", "AXC-OPS-06"), ("NET-*", "AXC-NET-01"),
	("END-*", "AXC-OPS-01"), ("CFG-*", "AXC-OPS-02"), ("TPM-*", "AXC-TPR-01"), ("CLD-*", "AXC-TPR-02"),
	("PRI-*", "AXC-PRV-01"), ("IRO-*", "AXC-INC-01"), ("THR-*", "AXC-INC-02"), ("AST-*", "AXC-AST-01"),
	("DCH-*", "AXC-DAT-02"), ("HRS-*", "AXC-HR-01"), ("SAT-*", "AXC-HR-02"), ("RSK-*", "AXC-RSK-01"),
	("CHG-*", "AXC-RSK-03"), ("TDA-*", "AXC-DAT-03"), ("WEB-*", "AXC-DAT-03"), ("GOV-*", "AXC-GOV-01"),
	("CPL-*", "AXC-GOV-05"), ("PES-*", "AXC-PHY-01"), ("AAT-*", "AXC-AI-02"), ("SEA-*", "AXC-NET-01"),
]

# Starter answer library — AlphaX template answers to tailor before approval (seeded as Draft).
ANSWERS = [
	("Access Control", "Do you enforce multi-factor authentication for remote, privileged and cloud access?",
		"multi-factor MFA 2FA two-factor VPN admin", "Yes",
		"Yes. Multi-factor authentication is enforced for all remote access, privileged accounts and cloud/SaaS administration. "
		"Exceptions require approval and are reviewed periodically.", "AXC-IAM-03"),
	("Access Control", "How often are user access rights reviewed?", "access review recertification entitlement",
		"Yes", "User access is reviewed at least quarterly by system owners; dormant accounts are disabled after 90 days and "
		"leavers are removed on their last working day.", "AXC-IAM-01"),
	("Data Protection", "Is customer data encrypted in transit and at rest?", "encryption TLS AES at rest in transit",
		"Yes", "Yes. Data in transit is protected with TLS 1.2 or higher, and data at rest is encrypted with AES-256 or "
		"equivalent provider-managed encryption. Keys are managed under our cryptography policy.", "AXC-DAT-01"),
	("Data Protection", "Where is customer data stored and processed?", "data residency hosting location Saudi Arabia region",
		"Yes", "Customer data is hosted in data centres inside the Kingdom of Saudi Arabia. Transfers outside the Kingdom happen "
		"only under a lawful transfer mechanism under the PDPL.", "AXC-TPR-02"),
	("Operations", "Do you perform regular vulnerability scanning and patching?", "vulnerability scan patch remediation SLA",
		"Yes", "Yes. Systems are scanned at least monthly. Critical vulnerabilities are remediated within 7 days, high within 30 days "
		"and medium within 90 days, with exceptions approved and tracked.", "AXC-OPS-03"),
	("Operations", "Do you conduct independent penetration testing?", "penetration test pentest ethical hacking",
		"Yes", "Yes. An independent penetration test of internet-facing systems is performed at least annually and after major "
		"changes. Findings are tracked to closure and retested.", "AXC-OPS-04"),
	("Operations", "Do you centrally log and monitor security events?", "logging monitoring SIEM SOC alerts retention",
		"Yes", "Yes. Security logs are centralised, time-synchronised and retained for at least 12 months, and alerts are "
		"monitored continuously.", "AXC-OPS-05"),
	("Business Continuity", "Do you have tested business continuity and disaster recovery plans?", "BCP DR disaster recovery continuity RTO RPO test",
		"Yes", "Yes. Business impact analysis sets recovery objectives for critical services. Continuity and disaster recovery plans "
		"are tested at least annually and improvements are tracked.", "AXC-BCM-01"),
	("Business Continuity", "How often are backups taken and restore-tested?", "backup restore immutable offline",
		"Yes", "Backups run at least daily with an offline or immutable copy. Restores are tested at least quarterly against "
		"recovery point and time objectives.", "AXC-OPS-06"),
	("Incident Response", "Do you have an incident response plan, and how quickly do you notify customers of a breach?",
		"incident response breach notification notify customers hours", "Yes",
		"Yes. A documented incident response plan is tested regularly. Customers are notified of incidents affecting their data "
		"without undue delay, and regulators are notified within legal deadlines (72 hours to SDAIA for qualifying personal data breaches).",
		"AXC-INC-01"),
	("Governance", "Do you have an information security policy approved by management?", "security policy ISMS governance",
		"Yes", "Yes. An information security policy approved by management is reviewed at least annually, published to all staff "
		"and acknowledged by them.", "AXC-GOV-01"),
	("Human Resources", "Do employees receive security awareness training?", "awareness training phishing simulation staff",
		"Yes", "Yes. All staff complete security awareness training on joining and at least annually, supplemented by phishing "
		"simulations.", "AXC-HR-02"),
	("Human Resources", "Are employees background-checked and bound by confidentiality agreements?", "background screening NDA confidentiality",
		"Yes", "Yes. Employees are screened in proportion to their role and sign confidentiality obligations as part of their "
		"employment terms.", "AXC-HR-01"),
	("Third Parties", "How do you manage security risks from your own suppliers and sub-processors?", "supplier vendor third party sub-processor due diligence",
		"Yes", "Suppliers are risk-tiered and assessed before onboarding and periodically. Contracts include security, audit and "
		"data-processing clauses. Our sub-processor list is published on our Trust Center.", "AXC-TPR-01"),
	("Privacy", "Do you comply with the Saudi Personal Data Protection Law (PDPL)?", "PDPL privacy personal data SDAIA",
		"Yes", "Yes. We maintain records of processing with lawful bases, handle data subject requests within the legal deadline, "
		"assess high-risk processing and follow PDPL breach-notification and cross-border transfer rules.", "AXC-PRV-01"),
	("Compliance", "Are you aligned with the NCA Essential Cybersecurity Controls?", "NCA ECC essential cybersecurity controls",
		"Yes", "Our control framework is mapped to NCA ECC-2:2024 and assessed periodically; remediation of gaps is tracked to closure.",
		"AXC-GOV-05"),
	("Physical Security", "How are your facilities and data centres physically protected?", "physical security data centre access CCTV",
		"Yes", "Facilities use badge-controlled access, visitor logging and CCTV. Data centres are provided by certified providers "
		"with layered physical and environmental controls.", "AXC-PHY-01"),
	("Application Security", "Do you follow a secure software development life cycle?", "SDLC secure development code review SAST DAST",
		"Yes", "Yes. Security requirements, secure coding standards, code review and automated security testing are part of our "
		"development life cycle, with separated development, test and production environments.", "AXC-DAT-03"),
	("AI", "Do you use AI in delivering the service, and how is it governed?", "artificial intelligence AI machine learning LLM governance",
		"Partial", "Where AI is used, each system is registered, risk-classified and evaluated before release, with human oversight "
		"and monitoring. Customer data is not used to train third-party models without agreement.", "AXC-AI-01"),
]

# Arabic phrasing of the library questions, so Arabic questionnaires match too
ANSWERS_AR = {
	"Do you enforce multi-factor authentication for remote, privileged and cloud access?": "هل تطبقون التحقق متعدد العوامل للدخول عن بعد والحسابات ذات الصلاحيات الهامة والخدمات السحابية؟",
	"How often are user access rights reviewed?": "كم مرة تتم مراجعة صلاحيات وصول المستخدمين؟",
	"Is customer data encrypted in transit and at rest?": "هل يتم تشفير بيانات العملاء أثناء النقل والتخزين؟",
	"Where is customer data stored and processed?": "أين يتم تخزين ومعالجة بيانات العملاء؟ هل البيانات مستضافة داخل المملكة؟",
	"Do you perform regular vulnerability scanning and patching?": "هل تقومون بفحص الثغرات وتحديث الأنظمة بشكل دوري؟",
	"Do you conduct independent penetration testing?": "هل تجرون اختبارات اختراق مستقلة؟",
	"Do you centrally log and monitor security events?": "هل يتم تسجيل ومراقبة الأحداث الأمنية مركزياً؟",
	"Do you have tested business continuity and disaster recovery plans?": "هل لديكم خطط مختبرة لاستمرارية الأعمال والتعافي من الكوارث؟",
	"How often are backups taken and restore-tested?": "كم مرة يتم أخذ النسخ الاحتياطية واختبار استعادتها؟",
	"Do you have an incident response plan, and how quickly do you notify customers of a breach?": "هل لديكم خطة للاستجابة للحوادث، وما سرعة إبلاغ العملاء عند حدوث اختراق؟",
	"Do you have an information security policy approved by management?": "هل لديكم سياسة أمن معلومات معتمدة من الإدارة؟",
	"Do employees receive security awareness training?": "هل يتلقى الموظفون تدريباً للتوعية بالأمن السيبراني؟",
	"How do you manage security risks from your own suppliers and sub-processors?": "كيف تديرون المخاطر الأمنية للموردين والمعالجين من الباطن؟",
	"Do you comply with the Saudi Personal Data Protection Law (PDPL)?": "هل تلتزمون بنظام حماية البيانات الشخصية في المملكة؟",
	"Are you aligned with the NCA Essential Cybersecurity Controls?": "هل تلتزمون بالضوابط الأساسية للأمن السيبراني الصادرة عن الهيئة الوطنية للأمن السيبراني؟",
	"How are your facilities and data centres physically protected?": "كيف تتم الحماية المادية للمرافق ومراكز البيانات؟",
	"Do you follow a secure software development life cycle?": "هل تتبعون دورة حياة آمنة لتطوير البرمجيات؟",
	"Do you use AI in delivering the service, and how is it governed?": "هل تستخدمون الذكاء الاصطناعي في تقديم الخدمة، وكيف تتم حوكمته؟",
}

TRAINING_COURSES = [
	("Security Awareness (Annual)", "التوعية بالأمن السيبراني (سنوي)", "Security Awareness", 1, 12, 30, 70),
	("Personal Data Protection (PDPL) Essentials", "أساسيات حماية البيانات الشخصية", "Privacy", 1, 24, 30, 70),
	("Phishing Simulation Follow-up", "متابعة محاكاة التصيد", "Phishing Simulation", 0, 0, 14, 0),
]
