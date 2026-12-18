# Copyright (c) 2026, Neotec Integrated Solutions
"""KSA regulatory catalogues added in 2.8.

Each set is an AlphaX summary at domain or subdomain level, written for assessment and tracking. Reference codes are
AlphaX codes unless the official numbering is shown; import the official controls with Import Requirements where the
regulator publishes them. Always confirm wording, thresholds and deadlines against the official document."""

NOTE = ("AlphaX summary for assessment and tracking, written in our own words. Confirm wording, scope and deadlines "
	"against the official document; import the official control text with Import Requirements where available.")


def _tree(domains, level="Subdomain"):
	"""domains: [(ref, title, title_ar, [(ref, title, title_ar, description)])] → requirement tuples."""
	out = []
	for d, t, ar, subs in domains:
		out.append((d, t, "Domain", 1, None, "", ar))
		for ref, st, sar, desc in subs:
			out.append((ref, st, level, 0, d, desc, sar))
	return out


# Category markers for the private-sector controls: A = large entity, B = SME
AM, AB = "Category A: mandatory. Category B: mandatory.", "Category A: mandatory. Category B: recommended."

NCNICC = [
	("NCN-1", "Cybersecurity Governance", "حوكمة الأمن السيبراني", [
		("NCN-1-1", "Cybersecurity strategy and function", "استراتيجية الأمن السيبراني والوحدة المختصة",
			AB + " Large entities run a cybersecurity function independent of IT that reports to the head of the entity; its head and sensitive roles are full-time, qualified Saudi nationals."),
		("NCN-1-2", "Cybersecurity policies and procedures", "سياسات وإجراءات الأمن السيبراني", AB + " Documented, approved, communicated and reviewed periodically."),
		("NCN-1-3", "Roles and responsibilities", "الأدوار والمسؤوليات", AB + " Defined and assigned, including separation from IT operations for large entities."),
		("NCN-1-4", "Cybersecurity risk management", "إدارة مخاطر الأمن السيبراني", AB + " A documented methodology aligned with NCA's national risk management framework."),
		("NCN-1-5", "Cybersecurity in human resources", "الأمن السيبراني في الموارد البشرية", AB + " Screening, confidentiality and access removal at exit."),
		("NCN-1-6", "Awareness and training", "التوعية والتدريب", AB + " Awareness for all staff and specialised training for key roles."),
		("NCN-1-7", "Periodic review and audit", "المراجعة والتدقيق الدوري", AB + " Large entities need an independent cybersecurity audit."),
		("NCN-1-8", "Compliance with laws and NCA requirements", "الالتزام بالتشريعات ومتطلبات الهيئة", AB + " Continuous compliance; NCA may assess at any time."),
	]),
	("NCN-2", "Cybersecurity Defence", "تعزيز الأمن السيبراني", [
		("NCN-2-1", "Asset management", "إدارة الأصول", AB + " Inventory of information and technology assets with owners."),
		("NCN-2-2", "Identity and access management", "إدارة هويات الدخول والصلاحيات", AM + " MFA for remote access is mandatory for every category."),
		("NCN-2-3", "System and processing facility protection", "حماية الأنظمة وأجهزة المعالجة", AM + " Hardening, malware protection and patch management."),
		("NCN-2-4", "Email protection", "حماية البريد الإلكتروني", AM + " Filtering plus SPF, DKIM and DMARC, aligned with NCA's email-security platform."),
		("NCN-2-5", "Network security", "أمن الشبكات", AM + " Firewalls and segmentation."),
		("NCN-2-6", "Mobile device security", "أمن الأجهزة المحمولة", AB),
		("NCN-2-7", "Data and information protection", "حماية البيانات والمعلومات", AB + " Protection according to classification."),
		("NCN-2-8", "Cryptography", "التشفير", AM + " Encryption in line with the National Cryptographic Standards."),
		("NCN-2-9", "Backup and recovery", "النسخ الاحتياطي والاستعادة", AM + " Backups with tested restoration."),
		("NCN-2-10", "Vulnerability management", "إدارة الثغرات", AM + " Regular scanning and timely patching."),
		("NCN-2-11", "Penetration testing", "اختبار الاختراق", AB),
		("NCN-2-12", "Event logs and monitoring", "سجلات الأحداث والمراقبة", AM + " Event logging enabled; large entities use an NCA-licensed managed SOC."),
		("NCN-2-13", "Incident and threat management", "إدارة الحوادث والتهديدات", AM + " Incidents are reported to NCA."),
		("NCN-2-14", "Physical security", "الأمن المادي", AB),
		("NCN-2-15", "Web application security", "أمن تطبيقات الويب", AB),
	]),
	("NCN-3", "Third-Party and Cloud Computing Cybersecurity", "الأمن السيبراني للأطراف الخارجية والحوسبة السحابية", [
		("NCN-3-1", "Third-party cybersecurity", "الأمن السيبراني للأطراف الخارجية", AB + " Contracts and SLAs include confidentiality and incident-communication terms."),
		("NCN-3-2", "Cloud and hosting cybersecurity", "الأمن السيبراني للحوسبة السحابية والاستضافة", AB + " Classify data before hosting, segregate tenants and get data back in a usable format at termination."),
	]),
]

CCC = [
	("CCC-1", "Cybersecurity Governance", "حوكمة الأمن السيبراني", [
		("CCC-1-1", "Cloud cybersecurity roles and policies", "أدوار وسياسات الأمن السيبراني السحابي", "Cloud-specific responsibilities, policies and the shared-responsibility split with each provider."),
		("CCC-1-2", "Cloud cybersecurity risk management", "إدارة مخاطر الأمن السيبراني السحابي", "Assess risks before adopting a cloud service and when it changes."),
		("CCC-1-3", "Compliance and periodic review", "الالتزام والمراجعة الدورية", "Track compliance with the cloud controls and review them periodically."),
		("CCC-1-4", "Cybersecurity in human resources", "الأمن السيبراني في الموارد البشرية", "Screening and awareness for staff with cloud administrative access."),
	]),
	("CCC-2", "Cybersecurity Defence", "تعزيز الأمن السيبراني", [
		("CCC-2-1", "Cloud asset management", "إدارة الأصول السحابية", "Inventory of cloud services, accounts, subscriptions and the data each holds."),
		("CCC-2-2", "Identity and access management", "إدارة الهويات والصلاحيات", "MFA for console and privileged access; least privilege; key and secret management."),
		("CCC-2-3", "Workload and configuration protection", "حماية أحمال العمل والإعدادات", "Secure baselines, configuration monitoring and hardening of cloud workloads."),
		("CCC-2-4", "Network security", "أمن الشبكات", "Segmentation, filtering and protected connectivity between cloud and on-premises."),
		("CCC-2-5", "Data protection and localisation", "حماية البيانات وتوطينها", "Protect data by classification and host it inside the Kingdom where the controls and regulations require."),
		("CCC-2-6", "Cryptography", "التشفير", "Encryption in transit and at rest; customer-controlled keys where classification requires."),
		("CCC-2-7", "Backup and recovery", "النسخ الاحتياطي والاستعادة", "Backups of cloud data and configuration with restore testing."),
		("CCC-2-8", "Vulnerability and patch management", "إدارة الثغرات والتحديثات", "Scan and remediate workloads and images on a defined timeline."),
		("CCC-2-9", "Logging and monitoring", "السجلات والمراقبة", "Collect provider and workload logs centrally and monitor them."),
		("CCC-2-10", "Incident management", "إدارة الحوادث", "Joint incident handling with the provider and reporting to NCA."),
	]),
	("CCC-3", "Cybersecurity Resilience", "صمود الأمن السيبراني", [
		("CCC-3-1", "Resilience of cloud services", "صمود الخدمات السحابية", "Continuity and disaster recovery covering provider outages."),
	]),
	("CCC-4", "Third-Party Cybersecurity", "الأمن السيبراني للأطراف الخارجية", [
		("CCC-4-1", "Cloud provider selection and contracts", "اختيار مزود الخدمة السحابية والتعاقد", "Use providers registered with CST for the data class; contracts cover security, data location, audit and exit."),
		("CCC-4-2", "Exit and data return", "الخروج وإعادة البيانات", "Return and secure deletion of data when the service ends."),
	]),
]

DCC = [
	("DCC-1", "Cybersecurity Governance", "حوكمة الأمن السيبراني", [
		("DCC-1-1", "Data cybersecurity roles and policies", "أدوار وسياسات الأمن السيبراني للبيانات", "Roles and policies for protecting data across its lifecycle."),
		("DCC-1-2", "Data cybersecurity risk management", "إدارة مخاطر الأمن السيبراني للبيانات", "Risk assessment of data-handling processes and systems."),
		("DCC-1-3", "Awareness and training", "التوعية والتدريب", "Training on handling data according to classification."),
	]),
	("DCC-2", "Cybersecurity Defence", "تعزيز الأمن السيبراني", [
		("DCC-2-1", "Data classification and labelling", "تصنيف البيانات ووسمها", "Classify and label data and apply handling rules per class."),
		("DCC-2-2", "Access to data", "الوصول إلى البيانات", "Need-to-know access, privileged access control and periodic review."),
		("DCC-2-3", "Data protection in storage, transit and use", "حماية البيانات أثناء التخزين والنقل والاستخدام", "Encryption, masking and data-loss prevention by classification."),
		("DCC-2-4", "Secure data disposal", "الإتلاف الآمن للبيانات", "Secure destruction of data and media at end of retention."),
		("DCC-2-5", "Printing, copying and removable media", "الطباعة والنسخ والوسائط القابلة للإزالة", "Controls on printing, copying and removable media for classified data."),
		("DCC-2-6", "Monitoring of data access", "مراقبة الوصول إلى البيانات", "Log and monitor access to sensitive data."),
	]),
	("DCC-3", "Third-Party Cybersecurity", "الأمن السيبراني للأطراف الخارجية", [
		("DCC-3-1", "Data shared with third parties", "البيانات المشاركة مع الأطراف الخارجية", "Contracts, minimum sharing and return or destruction of shared data."),
	]),
]

OTCC = [
	("OTCC-1", "Cybersecurity Governance", "حوكمة الأمن السيبراني", [
		("OTCC-1-1", "OT cybersecurity roles, strategy and policies", "أدوار واستراتيجية وسياسات أمن التقنية التشغيلية", "OT security ownership shared between engineering and cybersecurity."),
		("OTCC-1-2", "OT cybersecurity risk management", "إدارة مخاطر أمن التقنية التشغيلية", "Safety-aware risk assessment of industrial control systems."),
		("OTCC-1-3", "Cybersecurity in OT projects and change", "الأمن السيبراني في مشاريع وتغييرات التقنية التشغيلية", "Security requirements in OT projects, procurement and changes."),
		("OTCC-1-4", "Awareness and training for OT staff", "التوعية والتدريب لموظفي التقنية التشغيلية", "Training for engineers, operators and contractors."),
	]),
	("OTCC-2", "Cybersecurity Defence", "تعزيز الأمن السيبراني", [
		("OTCC-2-1", "OT asset inventory", "حصر أصول التقنية التشغيلية", "Inventory of controllers, HMIs, engineering workstations and their firmware."),
		("OTCC-2-2", "Network segmentation and remote access", "تقسيم الشبكات والوصول عن بعد", "Zones and conduits between IT and OT; controlled, recorded vendor remote access."),
		("OTCC-2-3", "System hardening and patching", "تقوية الأنظمة وتحديثها", "Hardened OT systems; patches tested and applied in maintenance windows."),
		("OTCC-2-4", "Malware protection and removable media", "الحماية من البرمجيات الضارة والوسائط", "Application allow-listing and scanning of removable media."),
		("OTCC-2-5", "Monitoring and logging", "المراقبة والسجلات", "Passive network monitoring and log collection for OT."),
		("OTCC-2-6", "Physical security of OT", "الأمن المادي للتقنية التشغيلية", "Physical protection of control rooms, cabinets and field devices."),
	]),
	("OTCC-3", "Cybersecurity Resilience", "صمود الأمن السيبراني", [
		("OTCC-3-1", "OT incident response and recovery", "الاستجابة لحوادث التقنية التشغيلية والتعافي", "Plans that keep the process safe; backups of configurations and logic."),
	]),
	("OTCC-4", "Third-Party Cybersecurity", "الأمن السيبراني للأطراف الخارجية", [
		("OTCC-4-1", "Vendors and integrators", "الموردون ومكاملو الأنظمة", "Security obligations for OT vendors, integrators and support providers."),
	]),
]

CSCC = [
	("CSCC-1", "Cybersecurity Governance", "حوكمة الأمن السيبراني", [
		("CSCC-1-1", "Critical system identification", "تحديد الأنظمة الحساسة", "Identify critical systems against the NCA criteria and keep the list current."),
		("CSCC-1-2", "Risk management of critical systems", "إدارة مخاطر الأنظمة الحساسة", "Assess risk at least yearly and on major change."),
		("CSCC-1-3", "Cybersecurity in the project and change lifecycle", "الأمن السيبراني في دورة المشاريع والتغيير", "Security review before go-live and for changes."),
		("CSCC-1-4", "Periodic review and audit", "المراجعة والتدقيق الدوري", "More frequent reviews and audits for critical systems."),
	]),
	("CSCC-2", "Cybersecurity Defence", "تعزيز الأمن السيبراني", [
		("CSCC-2-1", "Privileged access", "الصلاحيات المميزة", "Strict privileged-access management with session recording."),
		("CSCC-2-2", "System protection", "حماية الأنظمة", "Hardening, allow-listing and integrity monitoring."),
		("CSCC-2-3", "Network security", "أمن الشبكات", "Dedicated segments and strict filtering for critical systems."),
		("CSCC-2-4", "Data protection and cryptography", "حماية البيانات والتشفير", "Strong encryption and key management."),
		("CSCC-2-5", "Vulnerability management and penetration testing", "إدارة الثغرات واختبار الاختراق", "Shorter remediation timelines and regular testing."),
		("CSCC-2-6", "Monitoring", "المراقبة", "Continuous monitoring with defined response."),
	]),
	("CSCC-3", "Cybersecurity Resilience", "صمود الأمن السيبراني", [
		("CSCC-3-1", "Continuity and recovery of critical systems", "استمرارية الأنظمة الحساسة واستعادتها", "Tested recovery meeting the system's targets."),
	]),
	("CSCC-4", "Third-Party and Cloud Cybersecurity", "الأمن السيبراني للأطراف الخارجية والحوسبة السحابية", [
		("CSCC-4-1", "Third parties and hosting of critical systems", "الأطراف الخارجية واستضافة الأنظمة الحساسة", "Screened providers and hosting inside the Kingdom."),
	]),
]

NFCRM = [
	("NFCRM-1", "Governance of cybersecurity risk", "حوكمة مخاطر الأمن السيبراني", "Roles, risk committee, appetite and reporting lines for cybersecurity risk."),
	("NFCRM-2", "Context and scope", "السياق والنطاق", "Define the assets, services and stakeholders in scope."),
	("NFCRM-3", "Risk identification", "تحديد المخاطر", "Identify threats, vulnerabilities and impacts on assets and services."),
	("NFCRM-4", "Risk analysis and evaluation", "تحليل المخاطر وتقييمها", "Rate likelihood and impact with an approved method and compare to appetite."),
	("NFCRM-5", "Risk treatment", "معالجة المخاطر", "Choose and track treatment with owners and dates."),
	("NFCRM-6", "Monitoring and review", "المتابعة والمراجعة", "Monitor risks, indicators and treatment effectiveness."),
	("NFCRM-7", "Communication and reporting", "التواصل والإبلاغ", "Report cybersecurity risk to leadership and, where required, at national level."),
	("NFCRM-8", "Documentation and continual improvement", "التوثيق والتحسين المستمر", "Keep records of the process and improve it."),
]

SAMA_BCM = [
	("BCM-1", "BCM governance", "حوكمة إدارة استمرارية الأعمال", "Board-approved policy, BCM committee, roles and resources."),
	("BCM-2", "Business impact analysis", "تحليل أثر الأعمال", "Identify critical services and set RTO, RPO and maximum tolerable downtime."),
	("BCM-3", "Risk assessment", "تقييم المخاطر", "Assess disruption scenarios against critical services."),
	("BCM-4", "Continuity strategies", "استراتيجيات الاستمرارية", "Strategies for people, sites, technology, suppliers and data."),
	("BCM-5", "Business continuity plans", "خطط استمرارية الأعمال", "Documented plans per critical service with call trees."),
	("BCM-6", "IT disaster recovery", "التعافي من كوارث تقنية المعلومات", "DR site and capability meeting the BIA targets."),
	("BCM-7", "Crisis management and communication", "إدارة الأزمات والتواصل", "Crisis team, escalation and communication with SAMA, customers and media."),
	("BCM-8", "Testing and exercising", "الاختبار والتمارين", "Planned tests and exercises with tracked remediation."),
	("BCM-9", "Awareness and training", "التوعية والتدريب", "Training for staff with continuity roles."),
	("BCM-10", "Third-party continuity", "استمرارية الأطراف الخارجية", "Continuity of critical outsourced services."),
	("BCM-11", "Monitoring, review and reporting", "المتابعة والمراجعة والإبلاغ", "Periodic review and reporting of BCM status, including to SAMA where required."),
]

SAMA_ITGF = [
	("ITG-1", "IT governance and strategy", "حوكمة وتقنية المعلومات واستراتيجيتها", "IT strategy aligned to the business, with board oversight."),
	("ITG-2", "IT steering committee and roles", "لجنة توجيه تقنية المعلومات والأدوار", "Committee with charter, defined roles and segregation of duties."),
	("ITG-3", "IT policies and procedures", "سياسات وإجراءات تقنية المعلومات", "Approved and periodically reviewed policies."),
	("ITG-4", "IT risk management", "إدارة مخاطر تقنية المعلومات", "IT risks identified, assessed and reported within the enterprise risk process."),
	("ITG-5", "IT operations management", "إدارة عمليات تقنية المعلومات", "Capacity, availability, job scheduling and operations monitoring."),
	("ITG-6", "Change and release management", "إدارة التغيير والإصدار", "Approved, tested and documented changes with emergency-change control."),
	("ITG-7", "Project and system development", "المشاريع وتطوير الأنظمة", "Project governance and a controlled development lifecycle."),
	("ITG-8", "Incident and problem management", "إدارة الحوادث والمشكلات", "Logging, prioritisation, root-cause analysis and trend review."),
	("ITG-9", "IT asset and configuration management", "إدارة أصول وإعدادات تقنية المعلومات", "Inventory, licences and configuration baselines."),
	("ITG-10", "IT service and third-party management", "إدارة الخدمات والأطراف الخارجية", "Service levels and oversight of IT suppliers and outsourcing."),
	("ITG-11", "IT compliance and audit", "الالتزام والتدقيق في تقنية المعلومات", "Compliance monitoring and independent IT audit."),
]

SAMA_CFF = [
	("CFF-1", "Counter-fraud governance", "حوكمة مكافحة الاحتيال", "Board-approved strategy, a counter-fraud function and clear accountability."),
	("CFF-2", "Fraud risk assessment", "تقييم مخاطر الاحتيال", "Assess fraud risk across products, channels and processes, including new products."),
	("CFF-3", "Prevention controls", "ضوابط المنع", "Customer authentication, limits, segregation of duties and secure channels."),
	("CFF-4", "Detection and monitoring", "الكشف والمراقبة", "Real-time and post-event monitoring with rules and analytics."),
	("CFF-5", "Response and investigation", "الاستجابة والتحقيق", "Case management, investigation and recovery of losses."),
	("CFF-6", "Internal fraud", "الاحتيال الداخلي", "Screening, monitoring of employee activity and whistleblowing."),
	("CFF-7", "Customer awareness", "توعية العملاء", "Campaigns on scams and social engineering."),
	("CFF-8", "Staff training", "تدريب الموظفين", "Role-based counter-fraud training."),
	("CFF-9", "Reporting to SAMA and authorities", "الإبلاغ للبنك المركزي والجهات المختصة", "Report fraud cases and statistics as SAMA requires."),
	("CFF-10", "Information sharing", "مشاركة المعلومات", "Share fraud intelligence with the sector through approved channels."),
	("CFF-11", "Maturity self-assessment", "التقييم الذاتي للنضج", "Periodic gap assessment against the framework's maturity levels."),
]

SAMA_CRFR = [
	("CRFR-1", "Governance and roles", "الحوكمة والأدوار", "Accountable owner for cyber security and resilience from licensing onwards."),
	("CRFR-2", "Cyber and fraud risk in the business model", "مخاطر الأمن السيبراني والاحتيال في نموذج العمل", "Assess cyber security and fraud risks of the operating model."),
	("CRFR-3", "Asset management", "إدارة الأصول", "Inventory of information assets and their owners."),
	("CRFR-4", "Identity and access", "الهويات والصلاحيات", "MFA, least privilege and access reviews."),
	("CRFR-5", "Secure development and change", "التطوير والتغيير الآمن", "Security testing before release."),
	("CRFR-6", "Infrastructure and network security", "أمن البنية التحتية والشبكات", "Hardening, segmentation and malware protection."),
	("CRFR-7", "Data protection", "حماية البيانات", "Classification, encryption and PDPL compliance."),
	("CRFR-8", "Monitoring and incident response", "المراقبة والاستجابة للحوادث", "Monitoring, incident handling and reporting to SAMA."),
	("CRFR-9", "Resilience", "الصمود", "Backups, recovery and basic continuity arrangements."),
	("CRFR-10", "Third parties and cloud", "الأطراف الخارجية والحوسبة السحابية", "Due diligence and contracts for providers, including cloud."),
]

NDMO = [
	("NDMO-01", "Data governance", "حوكمة البيانات", "Data management office, roles, policies and a data strategy."),
	("NDMO-02", "Data catalogue and metadata", "فهرس البيانات والبيانات الوصفية", "Catalogue of data assets with business and technical metadata."),
	("NDMO-03", "Data quality", "جودة البيانات", "Quality rules, measurement and remediation."),
	("NDMO-04", "Data operations", "عمليات البيانات", "Storage, retention and operations of data platforms."),
	("NDMO-05", "Document and content management", "إدارة الوثائق والمحتوى", "Lifecycle of documents and records."),
	("NDMO-06", "Data architecture and modelling", "بنية البيانات ونمذجتها", "Target data architecture and models."),
	("NDMO-07", "Reference and master data management", "إدارة البيانات المرجعية والرئيسية", "Golden records and reference data stewardship."),
	("NDMO-08", "Business intelligence and analytics", "ذكاء الأعمال والتحليلات", "Governed reporting and analytics."),
	("NDMO-09", "Data sharing and interoperability", "مشاركة البيانات وقابلية التشغيل البيني", "Sharing agreements and interoperability standards."),
	("NDMO-10", "Data value realisation", "تحقيق قيمة البيانات", "Use cases that create value from data."),
	("NDMO-11", "Open data", "البيانات المفتوحة", "Publishing eligible data as open data."),
	("NDMO-12", "Freedom of information", "حرية المعلومات", "Handling public requests for information."),
	("NDMO-13", "Data classification", "تصنيف البيانات", "Classify data as Top Secret, Secret, Restricted or Public using an impact assessment."),
	("NDMO-14", "Personal data protection", "حماية البيانات الشخصية", "Privacy controls consistent with the PDPL."),
	("NDMO-15", "Data security and protection", "أمن البيانات وحمايتها", "Security controls for data, aligned with NCA requirements."),
]

SDAIA_AI = [
	("AIE", "AI Ethics Principles", "مبادئ أخلاقيات الذكاء الاصطناعي", [
		("AIE-1", "Integrity and fairness", "النزاهة والإنصاف", "Reduce bias from data and algorithms across the lifecycle."),
		("AIE-2", "Privacy and security", "الخصوصية والأمن", "Protect personal data and secure AI systems."),
		("AIE-3", "Humanity", "الإنسانية", "Keep AI human-centred and respectful of rights and values."),
		("AIE-4", "Social and environmental benefits", "المنافع الاجتماعية والبيئية", "Use AI for positive social and environmental outcomes."),
		("AIE-5", "Reliability and safety", "الموثوقية والسلامة", "Test AI systems so they perform as intended and fail safely."),
		("AIE-6", "Transparency and explainability", "الشفافية وقابلية التفسير", "Disclose AI use and explain outcomes to those affected."),
		("AIE-7", "Accountability and responsibility", "المساءلة والمسؤولية", "Named owners remain responsible for AI outcomes; the system itself is not."),
	]),
	("AIR", "AI Risk Management", "إدارة مخاطر الذكاء الاصطناعي", [
		("AIR-1", "AI inventory and classification", "حصر أنظمة الذكاء الاصطناعي وتصنيفها", "Register AI systems with purpose, owner and risk level."),
		("AIR-2", "AI risk identification and assessment", "تحديد وتقييم مخاطر الذكاء الاصطناعي", "Assess risks to people, the entity and society before deployment."),
		("AIR-3", "AI risk treatment and human oversight", "معالجة المخاطر والإشراف البشري", "Controls and human oversight proportionate to risk."),
		("AIR-4", "Monitoring and incident handling", "المراقبة ومعالجة الحوادث", "Monitor performance and drift; handle AI incidents."),
		("AIR-5", "Generative AI use", "استخدام الذكاء الاصطناعي التوليدي", "Rules for generative AI use, data input and output review."),
	]),
]

CST_CCRF = [
	("CCRF-1", "Use registered cloud providers", "استخدام مزودي خدمات سحابية مسجلين", "Check the provider is registered with CST in the class suitable for the data."),
	("CCRF-2", "Classify data before moving it to the cloud", "تصنيف البيانات قبل نقلها إلى السحابة", "Know the data class to choose the hosting location and provider class."),
	("CCRF-3", "Data location", "موقع البيانات", "Keep classified and government-related data in the Kingdom as the regulations require."),
	("CCRF-4", "Contract terms", "شروط التعاقد", "Service levels, security, breach notice, data return and termination terms in the contract."),
	("CCRF-5", "Breach and incident notice", "الإشعار بالاختراقات والحوادث", "Agree how the provider notifies you of incidents affecting your data."),
	("CCRF-6", "Data return and deletion on exit", "إعادة البيانات وحذفها عند الخروج", "Get data back and confirm deletion when the service ends."),
]

DGA_RISK = [
	("DGA-R1", "Risk management governance", "حوكمة إدارة المخاطر", "A risk function, policy and roles for digital government services."),
	("DGA-R2", "Risk methodology", "منهجية المخاطر", "An approved method aligned with recognised standards such as ISO 31000."),
	("DGA-R3", "Risk register for digital services", "سجل مخاطر الخدمات الرقمية", "Risks of each digital service recorded with owners."),
	("DGA-R4", "Risk treatment and follow-up", "معالجة المخاطر ومتابعتها", "Treatment plans tracked to completion."),
	("DGA-R5", "Reporting and DGA assessment", "الإبلاغ وتقييم الهيئة", "Report risk status and evidence for DGA's commitment assessments."),
	("DGA-R6", "Risk awareness", "التوعية بالمخاطر", "Training and awareness on digital service risks."),
]


def _flat(items, level="Requirement"):
	return [(r, t, level, 0, None, d, ar) for r, t, ar, d in items]


KSA_FRAMEWORKS = [
	{"framework_code": "NCA-NCNICC-1", "title": "NCA Cybersecurity Controls for Non-CNI Private Sector Entities (NCNICC-1:2025)",
		"title_ar": "ضوابط الأمن السيبراني لجهات القطاع الخاص غير المصنفة بنية تحتية وطنية حساسة", "version": "1:2025",
		"issuer": "National Cybersecurity Authority (NCA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Private-sector entities that are not critical national infrastructure, as notified by NCA. Category A (large): more than 250 staff "
			"or revenue above SAR 200m. Category B (SME): 6-249 staff or SAR 3m-200m revenue.",
		"source_note": NOTE, "requirements": _tree(NCNICC)},
	{"framework_code": "NCA-CCC-2", "title": "NCA Cloud Cybersecurity Controls (CCC-2:2024) — cloud tenant view",
		"title_ar": "ضوابط الأمن السيبراني للحوسبة السحابية (CCC-2:2024) — للمستفيدين", "version": "2:2024",
		"issuer": "National Cybersecurity Authority (NCA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Entities in ECC scope that use cloud services, and cloud service providers; an extension of ECC.",
		"source_note": NOTE, "requirements": _tree(CCC)},
	{"framework_code": "NCA-DCC-1", "title": "NCA Data Cybersecurity Controls (DCC-1:2022)", "title_ar": "ضوابط الأمن السيبراني للبيانات (DCC-1:2022)",
		"version": "1:2022", "issuer": "National Cybersecurity Authority (NCA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Entities in ECC scope, for data classified above Public; an extension of ECC.", "source_note": NOTE, "requirements": _tree(DCC)},
	{"framework_code": "NCA-OTCC-1", "title": "NCA Operational Technology Cybersecurity Controls (OTCC-1:2022)",
		"title_ar": "ضوابط الأمن السيبراني للأنظمة التشغيلية (OTCC-1:2022)", "version": "1:2022",
		"issuer": "National Cybersecurity Authority (NCA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Entities that own or operate industrial control systems in scope; an extension of ECC.", "source_note": NOTE, "requirements": _tree(OTCC)},
	{"framework_code": "NCA-CSCC-1", "title": "NCA Critical Systems Cybersecurity Controls (CSCC-1:2019)",
		"title_ar": "ضوابط الأمن السيبراني للأنظمة الحساسة (CSCC-1:2019)", "version": "1:2019",
		"issuer": "National Cybersecurity Authority (NCA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Systems an entity identifies as critical under the NCA criteria; an extension of ECC.", "source_note": NOTE, "requirements": _tree(CSCC)},
	{"framework_code": "NCA-NFCRM", "title": "NCA National Framework for Cybersecurity Risk Management", "title_ar": "الإطار الوطني لإدارة مخاطر الأمن السيبراني",
		"version": "2026", "issuer": "National Cybersecurity Authority (NCA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Reference methodology for managing cybersecurity risk at entity and national level.", "source_note": NOTE,
		"requirements": _flat(NFCRM, "Process Step")},
	{"framework_code": "SAMA-BCMF", "title": "SAMA Business Continuity Management Framework", "title_ar": "إطار إدارة استمرارية الأعمال - البنك المركزي السعودي",
		"version": "In force", "issuer": "Saudi Central Bank (SAMA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "SAMA-regulated entities.", "source_note": NOTE, "requirements": _flat(SAMA_BCM)},
	{"framework_code": "SAMA-ITGF", "title": "SAMA Information Technology Governance Framework", "title_ar": "إطار حوكمة تقنية المعلومات - البنك المركزي السعودي",
		"version": "In force", "issuer": "Saudi Central Bank (SAMA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "SAMA-regulated entities; applied together with the Cyber Security and BCM frameworks.", "source_note": NOTE, "requirements": _flat(SAMA_ITGF)},
	{"framework_code": "SAMA-CFF", "title": "SAMA Counter-Fraud Framework", "title_ar": "إطار مكافحة الاحتيال - البنك المركزي السعودي",
		"version": "Updated 2023", "issuer": "Saudi Central Bank (SAMA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "SAMA-regulated entities; maturity is assessed periodically.", "source_note": NOTE, "requirements": _flat(SAMA_CFF)},
	{"framework_code": "SAMA-CRFR", "title": "SAMA Cyber Resilience Fundamental Requirements", "title_ar": "المتطلبات الأساسية للصمود السيبراني - البنك المركزي السعودي",
		"version": "1.0 (2022)", "issuer": "Saudi Central Bank (SAMA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Entities seeking a SAMA licence or entering the regulatory sandbox; a baseline before full CSF and BCM compliance.",
		"source_note": NOTE, "requirements": _flat(SAMA_CRFR)},
	{"framework_code": "NDMO-DMPDP", "title": "National Data Management and Personal Data Protection Standards (NDMO)",
		"title_ar": "معايير إدارة البيانات الوطنية وحماية البيانات الشخصية", "version": "In force",
		"issuer": "National Data Management Office (SDAIA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Government entities and entities handling government data; results feed the National Data Index.",
		"source_note": NOTE, "requirements": _flat(NDMO, "Domain")},
	{"framework_code": "SDAIA-AI", "title": "SDAIA AI Ethics Principles and National AI Risk Management Framework",
		"title_ar": "مبادئ أخلاقيات الذكاء الاصطناعي والإطار الوطني لإدارة مخاطر الذكاء الاصطناعي", "version": "2023 / 2026",
		"issuer": "Saudi Data & AI Authority (SDAIA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Entities that develop, deploy or use AI in the Kingdom. A draft Responsible AI Policy proposes mandatory rules.",
		"source_note": NOTE, "requirements": _tree(SDAIA_AI, "Principle")},
	{"framework_code": "CST-CCRF", "title": "CST Cloud Computing Services Provisioning Regulations — customer obligations",
		"title_ar": "تنظيمات تقديم خدمات الحوسبة السحابية — التزامات المشترك", "version": "4 (in force 10 Oct 2023)",
		"issuer": "Communications, Space & Technology Commission (CST)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Entities buying cloud services in the Kingdom.", "source_note": NOTE, "requirements": _flat(CST_CCRF)},
	{"framework_code": "DGA-RISK", "title": "DGA Risk Management Controls for Digital Government", "title_ar": "ضوابط إدارة المخاطر للحكومة الرقمية",
		"version": "In force", "issuer": "Digital Government Authority (DGA)", "jurisdiction": "Saudi Arabia",
		"applies_to": "Government entities that offer services through digital platforms.", "source_note": NOTE, "requirements": _flat(DGA_RISK)},
]

# NCNICC builds on ECC: these pairs let ECC-2 results carry over (Equal = same subdomain, Intersect = partly)
NCNICC_FROM_ECC = [
	("1-1", "NCN-1-1", "Intersect"), ("1-2", "NCN-1-1", "Intersect"), ("1-3", "NCN-1-2", "Equal"), ("1-4", "NCN-1-3", "Equal"),
	("1-5", "NCN-1-4", "Equal"), ("1-9", "NCN-1-5", "Equal"), ("1-10", "NCN-1-6", "Equal"), ("1-8", "NCN-1-7", "Equal"),
	("1-7", "NCN-1-8", "Equal"),
	("2-1", "NCN-2-1", "Equal"), ("2-2", "NCN-2-2", "Equal"), ("2-3", "NCN-2-3", "Equal"), ("2-4", "NCN-2-4", "Equal"),
	("2-5", "NCN-2-5", "Equal"), ("2-6", "NCN-2-6", "Equal"), ("2-7", "NCN-2-7", "Equal"), ("2-8", "NCN-2-8", "Equal"),
	("2-9", "NCN-2-9", "Equal"), ("2-10", "NCN-2-10", "Equal"), ("2-11", "NCN-2-11", "Equal"), ("2-12", "NCN-2-12", "Intersect"),
	("2-13", "NCN-2-13", "Equal"), ("2-14", "NCN-2-14", "Equal"), ("2-15", "NCN-2-15", "Equal"),
	("4-1", "NCN-3-1", "Equal"), ("4-2", "NCN-3-2", "Intersect"),
]

# Regulatory watch: developments in 2026 (published_on, effective_on are what the sources state; None when not stated)
REG_WATCH = [
	("NCA issues cybersecurity controls for non-CNI private sector entities (NCNICC-1:2025)", "الهيئة الوطنية للأمن السيبراني تصدر ضوابط القطاع الخاص غير الحساس",
		"National Cybersecurity Authority (NCA)", "New Regulation", "High", "2026-01-16", None,
		"Minimum controls for private entities that are not CNI, tiered by size: large entities 65 mandatory controls across governance, defence and "
		"third-party/cloud; SMEs a core set of defence controls with governance and third-party controls recommended. NCA may assess at any time.",
		"https://www.tamimi.com/law-update/the-technology-issue-2026/articles/raising-the-baseline-what-the-ncas-new-non-cni-cybersecurity-controls-mean-for-private-sector-entities-in-saudi-arabia/"),
	("NCA publishes the National Framework for Cybersecurity Risk Management", "الهيئة تنشر الإطار الوطني لإدارة مخاطر الأمن السيبراني",
		"National Cybersecurity Authority (NCA)", "Circular / Guidance", "Medium", "2026-07-22", None,
		"A national reference methodology for managing cybersecurity risk at entity and national level. Align the risk methodology and register.",
		"https://nca.gov.sa/en/regulatory-documents/frameworks-and-standard-list/nfcrm/"),
	("SDAIA consults on amendments to the PDPL Implementing Regulations", "سدايا تطرح تعديلات اللائحة التنفيذية لنظام حماية البيانات الشخصية",
		"Saudi Data & AI Authority (SDAIA)", "Consultation", "High", "2026-10-06", None,
		"Draft changes include a general requirement to store personal data in the Kingdom, wider controller registration, a 20-business-day period to "
		"answer SDAIA requests and an impact assessment for processing with emerging technologies. Consultation closed 5 November 2026; still draft.",
		"https://www.akingump.com/en/insights/alerts/saudi-data-and-ai-authority-proposes-amendments-to-implementing-regulations-of-the-pdpl-10-key-proposed-changes"),
	("SDAIA sends PDPL compliance verification forms to registered controllers", "سدايا ترسل نماذج التحقق من الامتثال لجهات التحكم المسجلة",
		"Saudi Data & AI Authority (SDAIA)", "Enforcement Action", "High", "2026-07-07", None,
		"Registered controllers receive a verification form; enforcement committees are reviewing violations. Keep the processing register and evidence current.",
		"https://securiti.ai/blog/ksa-pdpl-what-organizations-need-to-know/"),
	("SDAIA launches the National AI Risk Management Framework", "سدايا تطلق الإطار الوطني لإدارة مخاطر الذكاء الاصطناعي",
		"Saudi Data & AI Authority (SDAIA)", "Circular / Guidance", "Medium", "2026-07-14", None,
		"A unified method to identify, assess, treat and monitor AI risk for government and private entities, built on the seven AI ethics principles.",
		"https://www.arabnews.com/node/2650846"),
	("SDAIA consults on a draft Responsible AI Policy with mandatory rules", "سدايا تطرح مسودة سياسة الذكاء الاصطناعي المسؤول",
		"Saudi Data & AI Authority (SDAIA)", "Consultation", "Medium", "2026-11-04", None,
		"Moves AI governance from voluntary guidance to supervision, phased in, starting with high-risk sectors and large companies.",
		"https://www.cliffordchance.com/content/dam/cliffordchance/briefings/2026/11/responsible-ai-policy-shift-guiding-regime-supervisory-one.pdf"),
	("NCA consults on licensing of cybersecurity services, products and solutions", "الهيئة تطرح إطار ترخيص خدمات ومنتجات وحلول الأمن السيبراني",
		"National Cybersecurity Authority (NCA)", "Consultation", "Medium", "2026-02-25", None,
		"A regulatory framework for licensing cybersecurity providers. Check that SOC, testing and consulting suppliers will hold the right licence.",
		"https://nca.gov.sa/en/news/2149/"),
	("SAMA issues the updated Oversight Framework for Payment Systems and Their Operators", "البنك المركزي يصدر إطار الرقابة المحدث لأنظمة المدفوعات ومشغليها",
		"Saudi Central Bank (SAMA)", "Amendment", "Medium", "2026-03-24", None,
		"Updated oversight expectations for payment systems and operators. Payment and fintech clients should run a gap review.",
		"https://sama.gov.sa/en-US/MediaCenter/News/pages/news-1134.aspx"),
]
