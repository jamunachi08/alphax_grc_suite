# Copyright (c) 2026, Neotec Integrated Solutions
"""Sector demo packs. Every organisation here is fictional and carries "(Demo)" in its name.

Shape of a pack (all keys optional except client):
  client          GRC Client Profile values
  context         (issue, issue_ar, Internal|External, category, effect)
  parties         (party, party_ar, type, relevance, needs)
  objectives      (objective, objective_ar, measure, target, progress, status, months)
  assets          (code, name, type, classification, hosting, C, I, A, personal, criticality)
  risks           (title, title_ar, category, likelihood, impact, [asset codes], [threats], [controls], treatment)
  kris            (name, risk index, unit, direction, target, amber, red, [readings])
  assessment      (framework, implemented %, partial %, not applicable %, title)
  journey         journey template name
  third_parties   (name, services, criticality, data_access, system_access, hosting, dpa, audit_right, [fourth parties])
  contracts       (title, third party index, outsourcing, material, criticality, months left, notice days, value, location, notified, exit plan)
  vulns           (title, asset code, severity, cvss, cve or None, source, days ago)
  incidents       (title, type, severity, days ago, status, personal, records)
  findings        (title, severity, source, framework, condition, recommendation, [action titles])
  processing      (activity, activity_ar, purpose, basis, data categories, sensitive, large scale, cross border, dpia)
  dsr             (requester, type, days ago)
  policies        (code, title, title_ar, category, [controls])
  bia             (process, process_ar, criticality, mtpd, rto, rpo, [asset codes], loss per day)
  engagement      (title, type, framework, status, scope)
  entities        auditable entities used as campaign targets: (name, type)
  raci            (title, title_ar, [(activity, activity_ar, R, A, C, I)])
  attack          {threat: [technique ids]}  and  mitigations {control: [mitigation ids]}
"""

NPO = {
	"label": "Non-Profit Organization", "label_ar": "منظمة غير ربحية", "prefix": "NPO",
	"client": {"client_code": "DEMO-NPO", "client_name": "Nakheel Hope Charitable Foundation (Demo)",
		"client_name_ar": "مؤسسة أمل النخيل الخيرية (تجريبي)", "sector": "Non-Profit", "engagement_type": "Retainer",
		"applicable_frameworks": "KSA-PDPL, NCA-ECC-2, ISO-31000-2018",
		"scope_notes": "Donor and beneficiary data, online donations, volunteer management, grant reporting to the sector regulator.",
		"appetite_strategic": "Moderate", "appetite_operational": "Moderate", "appetite_financial": "Low", "appetite_compliance": "Low",
		"appetite_cybersecurity": "Low", "appetite_privacy": "Low", "appetite_third_party": "Moderate", "appetite_reputational": "None",
		"appetite_statement": "Donor trust is our licence to operate: we accept no risk to donor or beneficiary data and keep fraud tolerance at zero."},
	"context": [
		("Sector regulator requires annual governance and financial-transparency reporting", "اشتراط الجهة المشرفة على القطاع تقارير سنوية للحوكمة والشفافية المالية",
			"External", "Legal and Regulatory", "Grant eligibility depends on clean governance reports."),
		("Small IT team relies on volunteers and a single managed service provider", "فريق تقنية صغير يعتمد على المتطوعين ومزود خدمة واحد",
			"Internal", "Organisational", "Key-person and supplier dependency."),
	],
	"parties": [
		("Individual and corporate donors", "المتبرعون من الأفراد والشركات", "Customer", "High", "Their data is protected and donations reach the stated cause."),
		("Non-profit sector regulator", "الجهة المشرفة على القطاع غير الربحي", "Regulator", "High", "Timely, accurate governance and financial reports."),
	],
	"objectives": [
		("Every donor-data system has MFA", "تفعيل التحقق متعدد العوامل لكل أنظمة بيانات المتبرعين", "Share of donor-data systems with MFA", "100%", 60, "On Track", 4),
		("PDPL processing register complete and reviewed", "اكتمال سجل أنشطة المعالجة ومراجعته", "Processing activities reviewed in the last 12 months", "100%", 40, "At Risk", 3),
	],
	"assets": [
		("NPO-DONOR", "Donor CRM", "Cloud Service", "Secret", "SaaS - Outside Kingdom", 5, 4, 3, 1, "Critical"),
		("NPO-PAY", "Online donation gateway", "Application", "Secret", "SaaS - In Kingdom", 5, 5, 4, 1, "Critical"),
		("NPO-BEN", "Beneficiary case files", "Information & Data", "Secret", "Cloud - In Kingdom", 5, 4, 3, 1, "High"),
		("NPO-ERP", "Finance and grants ledger (ERPNext)", "Application", "Restricted", "Cloud - In Kingdom", 4, 5, 4, 0, "High"),
		("NPO-M365", "Email and file sharing", "Cloud Service", "Restricted", "SaaS - Outside Kingdom", 4, 3, 4, 1, "High"),
		("NPO-VOL", "Volunteer portal", "Application", "Restricted", "SaaS - In Kingdom", 3, 3, 3, 1, "Medium"),
	],
	"risks": [
		("Donor database leaked through a compromised volunteer account", "تسرب قاعدة بيانات المتبرعين عبر حساب متطوع مخترق", "Data Privacy",
			"Likely", "Severe", ["NPO-DONOR", "NPO-M365"], ["Phishing and credential theft", "Privilege misuse"], ["AXC-IAM-01", "AXC-IAM-03", "AXC-HR-03"], "Mitigate"),
		("Donations diverted by fake campaign pages", "تحويل التبرعات عبر صفحات حملات مزيفة", "Fraud",
			"Possible", "Major", ["NPO-PAY"], ["Social engineering by phone or in person"], ["AXC-FIN-01"], "Mitigate"),
		("Beneficiary data kept longer than needed", "الاحتفاظ ببيانات المستفيدين أطول من اللازم", "Data Privacy",
			"Likely", "Moderate", ["NPO-BEN"], ["Mis-sent or mishandled sensitive information"], ["AXC-PRV-01", "AXC-DAT-02"], "Mitigate"),
		("Grant funds misreported to the regulator", "خطأ في الإفصاح عن أموال المنح للجهة المشرفة", "Regulatory & Compliance",
			"Possible", "Major", ["NPO-ERP"], ["Regulatory change"], ["AXC-GOV-03", "AXC-FIN-01"], "Mitigate"),
		("Sole IT provider exits without handover", "خروج مزود التقنية الوحيد دون تسليم", "Third Party",
			"Unlikely", "Major", ["NPO-ERP", "NPO-M365"], ["Supplier insolvency or exit", "Key person dependency or loss"], ["AXC-TPR-01"], "Transfer"),
		("Ransomware on shared drives stops case work", "توقف العمل على الحالات بسبب فدية على الملفات المشتركة", "Cybersecurity",
			"Possible", "Major", ["NPO-M365", "NPO-BEN"], ["Ransomware"], ["AXC-OPS-03", "AXC-OPS-06"], "Mitigate"),
		("Donor CRM hosted outside the Kingdom without a transfer basis", "استضافة نظام المتبرعين خارج المملكة دون أساس للنقل", "Data Privacy",
			"Likely", "Major", ["NPO-DONOR"], ["Regulatory change"], ["AXC-TPR-02", "AXC-PRV-02"], "Accept"),
	],
	"kris": [
		("Volunteer accounts without MFA", 0, "%", "Higher is Worse", 0, 10, 25, [38, 31, 22]),
		("Days to answer a donor data request", 2, "days", "Higher is Worse", 15, 25, 30, [21, 27, 18]),
	],
	"assessment": ("KSA-PDPL", 35, 35, 5, "PDPL readiness self-assessment"),
	"journey": "PDPL Readiness",
	"third_parties": [
		("Bayan Cloud CRM (Demo)", "Donor CRM and email campaigns", "Critical", "Personal Data", "Hosted Service", "Outside Kingdom", 0, 0,
			[("Global email relay (Demo)", "Bulk email delivery", "Outside Kingdom", 0)]),
		("Ataa Payments (Demo)", "Online donation processing", "Critical", "Personal Data", "Hosted Service", "In Kingdom", 1, 1, []),
		("Rafeeq IT Services (Demo)", "Managed IT and helpdesk", "High", "Internal", "Privileged", "In Kingdom", 1, 0, []),
	],
	"contracts": [
		("Donor CRM subscription", 0, 1, 0, "Critical", 2, 60, 85000, "Outside Kingdom", 0, 0),
		("Managed IT services", 2, 1, 0, "High", 9, 90, 140000, "In Kingdom", 0, 1),
	],
	"vulns": [
		("Donation site running an outdated logging library", "NPO-PAY", "Critical", 10.0, "CVE-2021-44228", "Scanner", 12),
		("Volunteer portal admin page reachable from the internet", "NPO-VOL", "High", 7.5, None, "Penetration Test", 30),
		("Shared mailbox without MFA", "NPO-M365", "High", 7.1, None, "Internal", 20),
		("Missing security headers on donation pages", "NPO-PAY", "Low", 3.1, None, "Scanner", 45),
	],
	"incidents": [
		("Volunteer phishing exposed donor export", "Personal Data Breach", "High", 6, "Contained", 1, 1800),
		("Fake donation page reported by a donor", "Fraud", "Medium", 18, "Closed", 0, 0),
	],
	"findings": [
		("No data processing agreement with the donor CRM provider", "High", "Assessment", "KSA-PDPL",
			"Donor data is processed abroad without a signed DPA or transfer mechanism.", "Sign a DPA with standard contractual clauses or move hosting in-Kingdom.",
			["Sign DPA with Bayan Cloud CRM", "Document the cross-border transfer basis"]),
		("Retention periods not defined for beneficiary files", "Medium", "Assessment", "KSA-PDPL",
			"Case files are kept indefinitely.", "Set retention per category and schedule deletion.", ["Approve the retention schedule"]),
		("Volunteer access not removed at exit", "High", "Self-Identified", None,
			"Seven former volunteers still had CRM access.", "Tie volunteer exit to access removal.", ["Quarterly volunteer access review"]),
	],
	"processing": [
		("Donor management and receipts", "إدارة المتبرعين والإيصالات", "Record donations, issue receipts and report to the regulator", "Contract",
			"Name, mobile, email, donation history, national ID for large gifts", 0, 1, 1, 0),
		("Beneficiary case management", "إدارة حالات المستفيدين", "Assess eligibility and deliver aid", "Public Interest",
			"Name, family size, income, health notes", 1, 1, 0, 1),
	],
	"dsr": [("Donor (Demo)", "Deletion", 12), ("Beneficiary (Demo)", "Access", 33)],
	"policies": [
		("NPO-PRV", "Donor and Beneficiary Privacy Policy", "سياسة خصوصية المتبرعين والمستفيدين", "Privacy", ["AXC-PRV-01", "AXC-PRV-02"]),
		("NPO-ACC", "Volunteer Access Policy", "سياسة وصول المتطوعين", "Information Security", ["AXC-IAM-01", "AXC-HR-03"]),
		("NPO-FRD", "Anti-Fraud and Donation Integrity Policy", "سياسة مكافحة الاحتيال ونزاهة التبرعات", "Finance", ["AXC-FIN-01"]),
	],
	"raci": ("Donor data governance", "حوكمة بيانات المتبرعين", [
		("Approve privacy notices", "اعتماد إشعارات الخصوصية", "Privacy Officer", "Secretary General", "Legal Advisor", "Board"),
		("Handle donor data requests", "معالجة طلبات بيانات المتبرعين", "Donor Relations", "Privacy Officer", "IT Provider", "Secretary General"),
		("Onboard and offboard volunteers", "إلحاق المتطوعين وإنهاؤهم", "Volunteer Coordinator", "HR Manager", "IT Provider", "Privacy Officer"),
	]),
	"attack": {"Phishing and credential theft": ["T1566", "T1078"], "Ransomware": ["T1486", "T1490"]},
	"mitigations": {"AXC-IAM-01": ["M1032"], "AXC-HR-03": ["M1018"], "AXC-OPS-03": ["M1053"]},
}

FINTECH = {
	"label": "Fintech", "label_ar": "التقنية المالية", "prefix": "FTC",
	"client": {"client_code": "DEMO-FTC", "client_name": "Qimam Pay (Demo)", "client_name_ar": "قمم للمدفوعات (تجريبي)", "sector": "Fintech",
		"engagement_type": "Ongoing Managed Service", "applicable_frameworks": "SAMA-CSF-1.0, PCI-DSS-4.0, KSA-PDPL, NCA-ECC-2",
		"scope_notes": "Licensed payment service provider: wallet app, card issuing through a sponsor bank, merchant acquiring APIs, cloud-native stack.",
		"appetite_strategic": "High", "appetite_operational": "Moderate", "appetite_financial": "Moderate", "appetite_compliance": "None",
		"appetite_cybersecurity": "Low", "appetite_privacy": "Low", "appetite_third_party": "Low", "appetite_reputational": "Low",
		"appetite_statement": "We move fast on product but take no compliance risk with the central bank and no card-data risk."},
	"context": [
		("Central bank licence conditions for payment service providers", "شروط ترخيص البنك المركزي لمقدمي خدمات المدفوعات", "External", "Legal and Regulatory",
			"Cyber, outsourcing and resilience requirements gate each new product."),
		("Rapid release cycle with daily deployments", "دورة إطلاق سريعة بنشر يومي", "Internal", "Technological", "Change risk on production payment flows."),
	],
	"parties": [
		("Saudi Central Bank", "البنك المركزي السعودي", "Regulator", "High", "Licence conditions, incident reporting, outsourcing approval."),
		("Sponsor bank and card scheme", "البنك الراعي وشبكة البطاقات", "Supplier or Partner", "High", "PCI DSS compliance and fraud limits."),
	],
	"objectives": [
		("PCI DSS 4.0 attestation without compensating controls", "شهادة PCI DSS 4.0 دون ضوابط تعويضية", "Open PCI requirements", "0", 70, "On Track", 5),
		("Card fraud below 0.05% of volume", "خفض احتيال البطاقات إلى أقل من 0.05% من الحجم", "Fraud loss as a share of volume", "0.05%", 55, "At Risk", 6),
	],
	"assets": [
		("FTC-WALLET", "Wallet mobile app", "Application", "Secret", "Cloud - In Kingdom", 5, 5, 5, 1, "Critical"),
		("FTC-CDE", "Cardholder data environment", "IT Infrastructure", "Top Secret", "Cloud - In Kingdom", 5, 5, 5, 1, "Critical"),
		("FTC-API", "Merchant payments API gateway", "Application", "Secret", "Cloud - In Kingdom", 4, 5, 5, 0, "Critical"),
		("FTC-KYC", "Customer onboarding and KYC", "Business Process", "Secret", "SaaS - In Kingdom", 5, 4, 4, 1, "High"),
		("FTC-K8S", "Kubernetes production cluster", "IT Infrastructure", "Secret", "Cloud - In Kingdom", 4, 5, 5, 0, "Critical"),
		("FTC-VPN", "Remote access VPN", "IT Infrastructure", "Restricted", "On-Premises", 4, 4, 4, 0, "High"),
		("FTC-DWH", "Analytics warehouse", "Information & Data", "Secret", "Cloud - Outside Kingdom", 5, 4, 3, 1, "High"),
	],
	"risks": [
		("Card data exposed through a misconfigured cloud bucket", "كشف بيانات البطاقات عبر حاوية سحابية سيئة الإعداد", "Cybersecurity",
			"Possible", "Severe", ["FTC-CDE"], ["Misconfiguration of cloud or system", "Data exfiltration"], ["AXC-NET-01", "AXC-DAT-01", "AXC-OPS-05"], "Mitigate"),
		("Account takeover drains customer wallets", "الاستيلاء على الحسابات واستنزاف المحافظ", "Fraud",
			"Likely", "Major", ["FTC-WALLET"], ["Brute-force or password spraying", "Phishing and credential theft"], ["AXC-IAM-01", "AXC-IAM-02"], "Mitigate"),
		("Faulty release double-charges merchants", "خطأ في إصدار يتسبب بخصم مزدوج على التجار", "Operational",
			"Possible", "Major", ["FTC-API"], ["Failed change or release"], ["AXC-OPS-02"], "Mitigate"),
		("Weak KYC lets mule accounts open", "ضعف التحقق من الهوية يسمح بفتح حسابات وسيطة", "Regulatory & Compliance",
			"Likely", "Severe", ["FTC-KYC"], ["Social engineering by phone or in person"], ["AXC-GOV-03"], "Mitigate"),
		("Cloud region outage stops payments", "انقطاع منطقة السحابة يوقف المدفوعات", "Business Continuity",
			"Unlikely", "Severe", ["FTC-K8S", "FTC-API"], ["Cloud provider outage"], ["AXC-BCM-01", "AXC-BCM-02"], "Mitigate"),
		("VPN appliance exploited before patch", "استغلال جهاز الشبكة الافتراضية قبل الترقيع", "Cybersecurity",
			"Likely", "Severe", ["FTC-VPN"], ["Exploitation of unpatched vulnerability"], ["AXC-OPS-04"], "Mitigate"),
		("Analytics data copied outside the Kingdom", "نسخ بيانات التحليلات خارج المملكة", "Data Privacy",
			"Possible", "Major", ["FTC-DWH"], ["Data exfiltration"], ["AXC-PRV-02", "AXC-DAT-03"], "Avoid"),
	],
	"kris": [
		("Critical vulnerabilities past due", 5, "count", "Higher is Worse", 0, 2, 5, [4, 3, 6]),
		("Fraud loss basis points", 1, "bps", "Higher is Worse", 5, 7, 10, [6, 8, 9]),
	],
	"assessment": ("PCI-DSS-4.0", 68, 22, 4, "PCI DSS 4.0 readiness"),
	"journey": "SAMA Cyber Security Framework",
	"third_parties": [
		("Nebula Cloud KSA (Demo)", "Cloud hosting for production", "Critical", "Sensitive Personal Data", "Hosted Service", "In Kingdom", 1, 1,
			[("Regional data centre operator (Demo)", "Colocation and power", "In Kingdom", 1)]),
		("Sanad KYC Services (Demo)", "Identity verification and liveness", "High", "Sensitive Personal Data", "Hosted Service", "In Kingdom", 1, 1, []),
		("Insight Analytics SaaS (Demo)", "Product analytics", "Medium", "Personal Data", "Hosted Service", "Outside Kingdom", 0, 0, []),
	],
	"contracts": [
		("Production cloud hosting", 0, 1, 1, "Critical", 20, 180, 2400000, "In Kingdom", 1, 1),
		("Identity verification services", 1, 1, 1, "High", 3, 90, 650000, "In Kingdom", 0, 0),
		("Product analytics subscription", 2, 0, 0, "Medium", 7, 30, 90000, "Outside Kingdom", 0, 0),
	],
	"vulns": [
		("VPN gateway vulnerable to unauthenticated code execution", "FTC-VPN", "Critical", 10.0, "CVE-2024-3400", "Vendor Advisory", 3),
		("SSL VPN out-of-bounds write", "FTC-VPN", "Critical", 9.6, "CVE-2024-21762", "Scanner", 9),
		("Debug endpoint left enabled in the payments API", "FTC-API", "High", 8.2, None, "Penetration Test", 15),
		("Container images with outdated base OS", "FTC-K8S", "Medium", 5.9, None, "Scanner", 40),
	],
	"incidents": [
		("Credential-stuffing wave against wallet logins", "Cybersecurity", "High", 4, "Eradicated", 1, 320),
		("Payment API latency breach for 90 minutes", "Availability", "Medium", 21, "Closed", 0, 0),
	],
	"findings": [
		("Quarterly ASV scan missed one external IP range", "High", "Audit", "PCI-DSS-4.0",
			"One merchant-facing range was not in the scan scope.", "Reconcile the external inventory with the scan scope every quarter.", ["Add range to ASV scope"]),
		("Outsourcing of KYC not notified to the central bank", "Critical", "Regulator", "SAMA-CSF-1.0",
			"Material outsourcing went live without the required notification.", "Notify and keep evidence of non-objection.", ["Submit outsourcing notification"]),
		("Production access without just-in-time approval", "Medium", "Control Test", "PCI-DSS-4.0",
			"Engineers hold standing admin rights on the cluster.", "Introduce just-in-time elevation with approval.", ["Roll out JIT access"]),
	],
	"processing": [
		("Customer onboarding and KYC", "إلحاق العملاء والتحقق من الهوية", "Verify identity under AML rules", "Legal Obligation",
			"Name, national ID, selfie, liveness result, address", 1, 1, 0, 1),
		("Transaction monitoring", "مراقبة العمليات", "Detect fraud and suspicious activity", "Legal Obligation", "Transactions, device data, location", 0, 1, 0, 0),
	],
	"dsr": [("Wallet customer (Demo)", "Copy", 8)],
	"policies": [
		("FTC-CDP", "Cardholder Data Protection Standard", "معيار حماية بيانات حاملي البطاقات", "Information Security", ["AXC-DAT-01", "AXC-NET-01"]),
		("FTC-CHG", "Secure Change and Release Procedure", "إجراء التغيير والإصدار الآمن", "Operations", ["AXC-OPS-02"]),
		("FTC-OUT", "Outsourcing and Cloud Policy", "سياسة الإسناد والحوسبة السحابية", "Third Party", ["AXC-TPR-01", "AXC-TPR-02"]),
	],
	"bia": [("Card authorisation", "تفويض البطاقات", "Critical", 4, 1, 0.1, ["FTC-API", "FTC-K8S", "FTC-CDE"], 1500000)],
	"raci": ("Payments security", "أمن المدفوعات", [
		("Maintain PCI DSS scope", "إدارة نطاق PCI DSS", "Security Engineering", "CISO", "Platform Team", "CEO"),
		("Approve production releases", "اعتماد الإصدارات للإنتاج", "Release Manager", "CTO", "CISO", "Customer Support"),
		("Report incidents to the central bank", "إبلاغ البنك المركزي بالحوادث", "CISO", "CEO", "Compliance", "Board Risk Committee"),
	]),
	"attack": {"Brute-force or password spraying": ["T1110", "T1078"], "Exploitation of unpatched vulnerability": ["T1190", "T1133"],
		"Data exfiltration": ["T1567", "T1530"]},
	"mitigations": {"AXC-IAM-01": ["M1032"], "AXC-IAM-02": ["M1026"], "AXC-OPS-04": ["M1051"], "AXC-NET-01": ["M1030"], "AXC-DAT-01": ["M1041"]},
}

FINANCE = {
	"label": "Financial Organization", "label_ar": "مؤسسة مالية", "prefix": "FIN",
	"client": {"client_code": "DEMO-FIN", "client_name": "Rawasi Finance Company (Demo)", "client_name_ar": "شركة رواسي للتمويل (تجريبي)",
		"sector": "Banking & Finance", "engagement_type": "Implementation Project", "applicable_frameworks": "SAMA-CSF-1.0, SOX-ITGC, ISO-22301-2019, KSA-PDPL",
		"scope_notes": "Consumer and SME finance company: loan origination, collections, core lending system, branch network.",
		"appetite_strategic": "Moderate", "appetite_operational": "Low", "appetite_financial": "Moderate", "appetite_compliance": "None",
		"appetite_cybersecurity": "Low", "appetite_privacy": "Low", "appetite_third_party": "Low", "appetite_reputational": "Low",
		"appetite_statement": "Credit risk is our business; operational, cyber and conduct risks are not and are kept low."},
	"context": [
		("Central bank cyber maturity target of level 3", "مستهدف البنك المركزي للنضج السيبراني عند المستوى 3", "External", "Legal and Regulatory",
			"Gaps must close before the next supervisory review."),
		("Core lending system nearing end of support", "اقتراب نظام الإقراض الأساسي من نهاية الدعم", "Internal", "Technological", "Upgrade project in flight."),
	],
	"parties": [
		("Saudi Central Bank", "البنك المركزي السعودي", "Regulator", "High", "Cyber maturity, BCM, outsourcing, consumer protection."),
		("Board audit committee", "لجنة المراجعة بالمجلس", "Shareholder or Board", "High", "Independent assurance on financial controls."),
	],
	"objectives": [
		("Reach cyber maturity level 3 in every subdomain", "بلوغ المستوى 3 من النضج في كل المجالات الفرعية", "Subdomains at level 3 or above", "100%", 65, "On Track", 8),
		("Zero repeat audit findings", "عدم تكرار ملاحظات التدقيق", "Repeat findings in the year", "0", 50, "At Risk", 12),
	],
	"assets": [
		("FIN-CORE", "Core lending system", "Application", "Secret", "On-Premises", 5, 5, 5, 1, "Critical"),
		("FIN-LOS", "Loan origination portal", "Application", "Secret", "Cloud - In Kingdom", 5, 5, 4, 1, "Critical"),
		("FIN-GL", "General ledger (ERPNext)", "Application", "Secret", "Cloud - In Kingdom", 4, 5, 4, 0, "High"),
		("FIN-AD", "Directory and privileged access", "IT Infrastructure", "Secret", "On-Premises", 5, 5, 5, 0, "Critical"),
		("FIN-COLL", "Collections dialler", "Application", "Restricted", "SaaS - In Kingdom", 4, 3, 4, 1, "Medium"),
		("FIN-FT", "Managed file transfer", "IT Infrastructure", "Secret", "On-Premises", 5, 4, 4, 1, "High"),
	],
	"risks": [
		("Unauthorised changes to loan interest rates in the core system", "تعديلات غير مصرح بها على معدلات الفائدة في النظام الأساسي", "Financial",
			"Possible", "Major", ["FIN-CORE"], ["Privilege misuse", "Malicious insider"], ["AXC-OPS-02", "AXC-IAM-03"], "Mitigate"),
		("Customer files stolen through the file-transfer server", "سرقة ملفات العملاء عبر خادم نقل الملفات", "Cybersecurity",
			"Likely", "Severe", ["FIN-FT"], ["Exploitation of unpatched vulnerability", "Data exfiltration"], ["AXC-OPS-04", "AXC-NET-02"], "Mitigate"),
		("End-of-support core platform fails during month end", "تعطل النظام الأساسي منتهي الدعم أثناء إقفال الشهر", "Technology",
			"Possible", "Major", ["FIN-CORE"], ["Software defect or end-of-support platform"], ["AXC-BCM-01"], "Mitigate"),
		("Mis-selling complaints trigger regulatory action", "شكاوى البيع غير الملائم تستدعي إجراءً رقابياً", "Regulatory & Compliance",
			"Possible", "Major", ["FIN-LOS"], ["Regulatory change"], ["AXC-GOV-05"], "Mitigate"),
		("Supplier bank change fraud on vendor payments", "احتيال تغيير الحساب البنكي للمورد", "Fraud",
			"Possible", "Moderate", ["FIN-GL"], ["Fraudulent supplier bank detail change", "Business email compromise / payment fraud"], ["AXC-FIN-01"], "Mitigate"),
		("Segregation of duties conflicts in the ledger", "تعارض الفصل بين المهام في دفتر الأستاذ", "Financial",
			"Likely", "Moderate", ["FIN-GL"], ["Incorrect access rights assigned"], ["AXC-IAM-02"], "Mitigate"),
	],
	"kris": [
		("Privileged accounts without review", 0, "count", "Higher is Worse", 0, 3, 8, [5, 4, 2]),
		("Open audit findings past due", 5, "count", "Higher is Worse", 0, 3, 6, [7, 5, 4]),
	],
	"assessment": ("SAMA-CSF-1.0", 62, 25, 3, "Cyber security framework self-assessment"),
	"journey": "SAMA Cyber Security Framework",
	"engagement": ("IT general controls audit (Demo)", "IT Audit", "SOX-ITGC", "Fieldwork", "Access, change and operations controls over the core lending system and GL."),
	"third_parties": [
		("Masar Core Banking Support (Demo)", "Core lending system support", "Critical", "Sensitive Personal Data", "Remote Support", "In Kingdom", 1, 1, []),
		("Tahseel Collections (Demo)", "Outsourced collections", "High", "Personal Data", "Hosted Service", "In Kingdom", 1, 1,
			[("Call recording provider (Demo)", "Call recording storage", "In Kingdom", 0)]),
		("Archive Plus (Demo)", "Physical records storage", "Medium", "Personal Data", "None", "In Kingdom", 1, 1, []),
	],
	"contracts": [
		("Core system support and maintenance", 0, 1, 1, "Critical", 14, 180, 1800000, "In Kingdom", 1, 0),
		("Collections outsourcing", 1, 1, 1, "High", 2, 90, 950000, "In Kingdom", 1, 1),
	],
	"vulns": [
		("File transfer server SQL injection", "FIN-FT", "Critical", 9.8, "CVE-2023-34362", "Vendor Advisory", 25),
		("Load balancer management interface bypass", "FIN-LOS", "Critical", 9.8, "CVE-2022-1388", "Scanner", 60),
		("Service accounts with non-expiring passwords", "FIN-AD", "High", 7.2, None, "Audit", 35),
		("Weak TLS on collections dialler", "FIN-COLL", "Medium", 5.3, None, "Scanner", 50),
	],
	"incidents": [
		("Business email compromise attempt on treasury", "Fraud", "High", 9, "Closed", 0, 0),
		("Collections agent shared customer list on messaging app", "Personal Data Breach", "Medium", 27, "Recovered", 1, 240),
	],
	"findings": [
		("Developers can deploy to the core system without approval", "High", "Audit", "SOX-ITGC",
			"Three changes reached production without CAB approval.", "Enforce approval in the deployment pipeline.", ["Lock production deploy to the release team"]),
		("User access reviews not evidenced for Q3", "Medium", "Audit", "SOX-ITGC",
			"Review sign-off missing for two applications.", "Run reviews in the GRC app with sign-off.", ["Complete Q3 access reviews"]),
		("Disaster recovery test did not meet the RTO", "High", "Control Test", "ISO-22301-2019",
			"Core system recovery took 11 hours against a 6-hour target.", "Automate recovery runbooks and retest.", ["Retest DR for the core system"]),
	],
	"processing": [
		("Loan origination and credit scoring", "إنشاء القروض والتقييم الائتماني", "Assess and grant financing", "Contract",
			"Identity, income, credit bureau report, employer", 0, 1, 0, 1),
		("Collections", "التحصيل", "Recover overdue amounts", "Contract", "Contact details, balance, call recordings", 0, 1, 0, 0),
	],
	"dsr": [("Borrower (Demo)", "Correction", 5)],
	"policies": [
		("FIN-ACC", "Privileged Access Management Standard", "معيار إدارة الصلاحيات المميزة", "Information Security", ["AXC-IAM-02", "AXC-IAM-03"]),
		("FIN-BCM", "Business Continuity Policy", "سياسة استمرارية الأعمال", "Business Continuity", ["AXC-BCM-01", "AXC-BCM-02"]),
		("FIN-OUT", "Outsourcing Policy", "سياسة الإسناد", "Third Party", ["AXC-TPR-01"]),
	],
	"bia": [("Loan disbursement", "صرف التمويل", "Critical", 24, 6, 1, ["FIN-CORE", "FIN-LOS"], 900000),
		("Collections", "التحصيل", "High", 72, 24, 4, ["FIN-COLL"], 150000)],
	"raci": ("Financial controls", "الضوابط المالية", [
		("Approve core system changes", "اعتماد تغييرات النظام الأساسي", "IT Change Manager", "CIO", "Head of Credit", "Internal Audit"),
		("Review privileged access quarterly", "مراجعة الصلاحيات المميزة ربع سنوياً", "Application Owners", "CISO", "IT Operations", "Audit Committee"),
		("Close the books each month", "إقفال الحسابات شهرياً", "Financial Controller", "CFO", "Treasury", "CEO"),
	]),
	"attack": {"Exploitation of unpatched vulnerability": ["T1190"], "Business email compromise / payment fraud": ["T1566", "T1534"],
		"Malicious insider": ["T1078", "T1565"]},
	"mitigations": {"AXC-OPS-04": ["M1051"], "AXC-IAM-03": ["M1026"], "AXC-OPS-02": ["M1047"]},
}

SEMIGOV = {
	"label": "Semi-Government", "label_ar": "شبه حكومي", "prefix": "SGV",
	"client": {"client_code": "DEMO-SGV", "client_name": "Sarawat Water and Power Company (Demo)", "client_name_ar": "شركة السروات للمياه والكهرباء (تجريبي)",
		"sector": "Semi-Government", "engagement_type": "Retainer", "applicable_frameworks": "NCA-ECC-2, ISO-22301-2019, ISO-27001-2022, KSA-PDPL",
		"scope_notes": "State-owned utility: desalination and power plants (OT), customer billing, field workforce, government reporting.",
		"appetite_strategic": "Moderate", "appetite_operational": "Low", "appetite_financial": "Moderate", "appetite_compliance": "None",
		"appetite_cybersecurity": "None", "appetite_privacy": "Low", "appetite_third_party": "Low", "appetite_reputational": "Low",
		"appetite_statement": "Service continuity for water and power comes first; no tolerance for cyber risk to operational technology."},
	"context": [
		("National cybersecurity controls apply to critical national infrastructure", "انطباق ضوابط الأمن السيبراني الوطنية على البنية التحتية الحساسة",
			"External", "Legal and Regulatory", "OT and IT must both meet national controls."),
		("Peak summer demand stretches plant capacity", "الطلب الصيفي المرتفع يضغط على قدرة المحطات", "External", "Environmental", "Outages have wide public impact."),
	],
	"parties": [
		("Shareholding ministry", "الوزارة المالكة", "Shareholder or Board", "High", "Reliable service, KPIs and governance reporting."),
		("Residential and industrial customers", "العملاء السكنيون والصناعيون", "Customer", "High", "Continuous supply, accurate bills, data protection."),
	],
	"objectives": [
		("Segment every plant OT network from IT", "فصل شبكات التقنية التشغيلية في كل محطة عن تقنية المعلومات", "Plants with verified segmentation", "100%", 45, "At Risk", 9),
		("ISO 22301 certification for water supply", "الحصول على شهادة ISO 22301 لإمدادات المياه", "Certification audit passed", "Yes", 30, "Planned", 12),
	],
	"assets": [
		("SGV-SCADA", "Desalination plant SCADA", "IT Infrastructure", "Top Secret", "On-Premises", 4, 5, 5, 0, "Critical"),
		("SGV-BILL", "Customer billing system", "Application", "Secret", "Cloud - In Kingdom", 5, 5, 4, 1, "Critical"),
		("SGV-GIS", "Network GIS", "Application", "Restricted", "On-Premises", 3, 4, 4, 0, "High"),
		("SGV-FIELD", "Field workforce mobile app", "Application", "Restricted", "SaaS - In Kingdom", 3, 3, 4, 1, "Medium"),
		("SGV-ERP", "ERP (finance, procurement, HR)", "Application", "Secret", "Cloud - In Kingdom", 4, 5, 4, 1, "High"),
		("SGV-RAS", "Vendor remote access gateway", "IT Infrastructure", "Secret", "On-Premises", 4, 5, 4, 0, "Critical"),
	],
	"risks": [
		("Attack on plant SCADA disrupts water supply", "هجوم على أنظمة التحكم في المحطة يعطل إمدادات المياه", "Cybersecurity",
			"Possible", "Severe", ["SGV-SCADA", "SGV-RAS"], ["Advanced persistent threat espionage", "Exploitation of unpatched vulnerability"],
			["AXC-NET-01", "AXC-NET-02", "AXC-OPS-04"], "Mitigate"),
		("Vendor remote access used as an entry point", "استخدام وصول الموردين عن بعد كنقطة دخول", "Third Party",
			"Likely", "Severe", ["SGV-RAS"], ["Supply-chain compromise of a supplier"], ["AXC-TPR-01", "AXC-IAM-03"], "Mitigate"),
		("Extreme heat trips cooling at the data centre", "الحرارة الشديدة تعطل التبريد في مركز البيانات", "Business Continuity",
			"Possible", "Major", ["SGV-BILL", "SGV-ERP"], ["Extreme heat or cooling failure", "Power failure"], ["AXC-PHY-01", "AXC-BCM-01"], "Mitigate"),
		("Billing errors trigger public complaints", "أخطاء الفواتير تثير شكاوى عامة", "Operational",
			"Possible", "Major", ["SGV-BILL"], ["Software defect or end-of-support platform"], ["AXC-OPS-02"], "Mitigate"),
		("Procurement collusion on plant maintenance contracts", "تواطؤ في مشتريات عقود صيانة المحطات", "Fraud",
			"Unlikely", "Major", ["SGV-ERP"], ["Malicious insider"], ["AXC-GOV-03", "AXC-FIN-01"], "Mitigate"),
		("Loss of key OT engineers", "فقدان مهندسي التقنية التشغيلية الرئيسيين", "People",
			"Likely", "Moderate", ["SGV-SCADA"], ["Key person dependency or loss"], ["AXC-HR-01"], "Accept"),
	],
	"kris": [
		("OT assets with unsupported firmware", 0, "%", "Higher is Worse", 5, 15, 30, [34, 29, 26]),
		("Unplanned outage minutes per month", 2, "minutes", "Higher is Worse", 30, 60, 120, [45, 80, 55]),
	],
	"assessment": ("NCA-ECC-2", 55, 30, 6, "NCA ECC-2 compliance assessment"),
	"journey": "ISO 22301 Business Continuity",
	"engagement": ("OT security governance audit (Demo)", "Internal", "NCA-ECC-2", "Planning", "OT asset inventory, remote access, segmentation and patching at two plants."),
	"third_parties": [
		("Delta Automation Services (Demo)", "SCADA maintenance and support", "Critical", "Internal", "Privileged", "In Kingdom", 1, 1,
			[("OEM support centre (Demo)", "Second-line SCADA support", "Outside Kingdom", 1)]),
		("Smart Meter Networks (Demo)", "Meter data collection", "High", "Personal Data", "Hosted Service", "In Kingdom", 1, 0, []),
		("Field Force SaaS (Demo)", "Workforce scheduling", "Medium", "Personal Data", "Hosted Service", "In Kingdom", 1, 1, []),
	],
	"contracts": [
		("SCADA maintenance framework agreement", 0, 1, 1, "Critical", 30, 180, 4200000, "Mixed", 0, 0),
		("Meter data services", 1, 1, 0, "High", 5, 90, 1100000, "In Kingdom", 0, 1),
	],
	"vulns": [
		("Network switch web UI privilege escalation", "SGV-RAS", "Critical", 10.0, "CVE-2023-20198", "Vendor Advisory", 14),
		("Remote access gateway session hijack", "SGV-RAS", "Critical", 9.4, "CVE-2023-4966", "Scanner", 40),
		("HMI workstations on unsupported Windows", "SGV-SCADA", "High", 8.1, None, "Audit", 120),
		("GIS server default credentials", "SGV-GIS", "High", 7.5, None, "Penetration Test", 18),
	],
	"incidents": [
		("Malware found on engineering laptop at plant", "Cybersecurity", "Critical", 3, "Contained", 0, 0),
		("Billing portal outage on bill date", "Availability", "High", 16, "Closed", 0, 0),
	],
	"findings": [
		("Plant OT network reachable from corporate IT", "Critical", "Assessment", "NCA-ECC-2",
			"Flat routing between IT and OT at Plant 2.", "Deploy an industrial DMZ and deny by default.", ["Design industrial DMZ", "Firewall rules review"]),
		("Vendor remote sessions not recorded", "High", "Audit", "NCA-ECC-2",
			"No session recording for SCADA vendor access.", "Route vendor access through a recorded jump host.", ["Deploy recorded jump host"]),
		("BIA not approved for water treatment", "Medium", "Assessment", "ISO-22301-2019",
			"Recovery targets are drafts.", "Approve the BIA and align plans.", ["Approve water treatment BIA"]),
	],
	"processing": [
		("Customer billing and collections", "الفوترة والتحصيل", "Bill consumption and collect payments", "Contract",
			"Name, address, meter readings, payment history", 0, 1, 0, 0),
		("Smart meter consumption analytics", "تحليلات استهلاك العدادات الذكية", "Detect leaks and manage demand", "Public Interest",
			"Interval consumption, address", 0, 1, 0, 1),
	],
	"dsr": [("Utility customer (Demo)", "Access", 20)],
	"policies": [
		("SGV-OTS", "OT Security Standard", "معيار أمن التقنية التشغيلية", "Cybersecurity", ["AXC-NET-01", "AXC-NET-02"]),
		("SGV-RAV", "Vendor Remote Access Procedure", "إجراء وصول الموردين عن بعد", "Third Party", ["AXC-TPR-01", "AXC-IAM-03"]),
		("SGV-BCP", "Water Supply Continuity Plan", "خطة استمرارية إمدادات المياه", "Business Continuity", ["AXC-BCM-01"]),
	],
	"bia": [("Water production and dispatch", "إنتاج المياه وضخها", "Critical", 12, 4, 1, ["SGV-SCADA", "SGV-RAS"], 3000000),
		("Customer billing", "فوترة العملاء", "High", 120, 48, 24, ["SGV-BILL"], 400000)],
	"raci": ("OT security", "أمن التقنية التشغيلية", [
		("Approve vendor remote access", "اعتماد وصول الموردين عن بعد", "OT Security Lead", "Plant Director", "Vendor Manager", "CISO"),
		("Patch OT systems", "تحديث أنظمة التقنية التشغيلية", "OT Engineers", "Head of Operations", "OEM", "CISO"),
		("Report OT incidents to the national authority", "إبلاغ الجهة الوطنية بحوادث التقنية التشغيلية", "CISO", "CEO", "Plant Director", "Board"),
	]),
	"attack": {"Advanced persistent threat espionage": ["T1133", "T1021"], "Supply-chain compromise of a supplier": ["T1195", "T1199"]},
	"mitigations": {"AXC-NET-01": ["M1030"], "AXC-NET-02": ["M1037"], "AXC-TPR-01": ["M1035"], "AXC-OPS-04": ["M1051"]},
}

GOV = {
	"label": "Government", "label_ar": "جهة حكومية", "prefix": "GOV",
	"client": {"client_code": "DEMO-GOV", "client_name": "Al-Rimal Municipal Services Authority (Demo)", "client_name_ar": "هيئة الرمال للخدمات البلدية (تجريبي)",
		"sector": "Government", "engagement_type": "Ongoing Managed Service", "applicable_frameworks": "NCA-ECC-2, KSA-PDPL, ISO-27001-2022",
		"scope_notes": "Municipal licensing, permits and inspections; citizen portal; three directorates; integration with national platforms.",
		"appetite_strategic": "Moderate", "appetite_operational": "Low", "appetite_financial": "Low", "appetite_compliance": "None",
		"appetite_cybersecurity": "None", "appetite_privacy": "None", "appetite_third_party": "Low", "appetite_reputational": "Low",
		"appetite_statement": "Citizen services must be secure, lawful and available; we accept no risk to citizen data or national-platform integrations."},
	"context": [
		("National cybersecurity and data-management controls are mandatory", "إلزامية ضوابط الأمن السيبراني وإدارة البيانات الوطنية", "External",
			"Legal and Regulatory", "Compliance is reported to national bodies."),
		("Digital transformation moves services online", "التحول الرقمي ينقل الخدمات إلى الإنترنت", "Internal", "Strategic", "Larger attack surface and more personal data."),
	],
	"parties": [
		("Citizens and businesses", "المواطنون وقطاع الأعمال", "Customer", "High", "Fast, secure services and protection of personal data."),
		("National cybersecurity authority", "الجهة الوطنية للأمن السيبراني", "Regulator", "High", "Compliance with national controls and incident reporting."),
	],
	"objectives": [
		("Full compliance with national essential controls", "الامتثال الكامل للضوابط الأساسية الوطنية", "ECC requirements implemented", "100%", 58, "On Track", 10),
		("Permit applications processed online", "معالجة طلبات التراخيص إلكترونياً", "Share of permits processed online", "95%", 80, "On Track", 6),
	],
	"assets": [
		("GOV-PORTAL", "Citizen services portal", "Application", "Secret", "Cloud - In Kingdom", 4, 5, 5, 1, "Critical"),
		("GOV-PERMIT", "Permits and licensing system", "Application", "Secret", "Cloud - In Kingdom", 4, 5, 5, 1, "Critical"),
		("GOV-INSP", "Inspections mobile app", "Application", "Restricted", "Cloud - In Kingdom", 3, 4, 4, 1, "High"),
		("GOV-ESB", "Integration bus to national platforms", "IT Infrastructure", "Secret", "On-Premises", 4, 5, 5, 0, "Critical"),
		("GOV-DMS", "Correspondence and document management", "Application", "Secret", "On-Premises", 5, 4, 3, 1, "High"),
		("GOV-WIKI", "Collaboration server", "Application", "Restricted", "On-Premises", 4, 3, 3, 0, "Medium"),
	],
	"risks": [
		("Citizen data leaked from the services portal", "تسرب بيانات المواطنين من بوابة الخدمات", "Data Privacy",
			"Possible", "Severe", ["GOV-PORTAL"], ["Web application attack (injection, XSS)", "Data exfiltration"], ["AXC-OPS-05", "AXC-DAT-01"], "Mitigate"),
		("Integration bus outage stops permit issuance", "انقطاع ناقل التكامل يوقف إصدار التراخيص", "Business Continuity",
			"Possible", "Major", ["GOV-ESB", "GOV-PERMIT"], ["Telecommunications outage", "Capacity exhaustion"], ["AXC-BCM-01", "AXC-BCM-02"], "Mitigate"),
		("Bribery in inspection outcomes", "رشوة في نتائج التفتيش", "Fraud",
			"Possible", "Major", ["GOV-INSP"], ["Malicious insider"], ["AXC-GOV-03", "AXC-GOV-04"], "Mitigate"),
		("Collaboration server exploited for initial access", "استغلال خادم التعاون للوصول الأولي", "Cybersecurity",
			"Likely", "Severe", ["GOV-WIKI"], ["Exploitation of unpatched vulnerability"], ["AXC-OPS-04"], "Mitigate"),
		("Records retained against the national archive schedule", "حفظ السجلات خلافاً لجدول الأرشفة الوطني", "Regulatory & Compliance",
			"Likely", "Moderate", ["GOV-DMS"], ["Regulatory change"], ["AXC-DAT-02"], "Mitigate"),
		("DDoS during peak permit season", "هجوم حجب الخدمة في موسم التراخيص", "Cybersecurity",
			"Possible", "Major", ["GOV-PORTAL"], ["Distributed denial of service"], ["AXC-NET-01"], "Transfer"),
	],
	"kris": [
		("Portal availability", 1, "%", "Lower is Worse", 99.9, 99.5, 99.0, [99.95, 99.7, 99.92]),
		("Phishing simulation click rate", 0, "%", "Higher is Worse", 3, 8, 15, [12, 9, 7]),
	],
	"assessment": ("NCA-ECC-2", 58, 28, 4, "NCA ECC-2 annual assessment"),
	"journey": "NCA ECC-2 Compliance",
	"campaign": ("NCA ECC-2 directorate campaign", "NCA-ECC-2"),
	"entities": [("Licensing Directorate (Demo)", "Function"), ("Inspections Directorate (Demo)", "Function"), ("Digital Services Directorate (Demo)", "Function")],
	"engagement": ("Citizen data protection audit (Demo)", "Internal", "KSA-PDPL", "Reporting", "Portal and permits: lawful basis, retention, access and breach handling."),
	"third_parties": [
		("Watani Hosting (Demo)", "Government cloud hosting", "Critical", "Sensitive Personal Data", "Hosted Service", "In Kingdom", 1, 1, []),
		("Smart Inspect Systems (Demo)", "Inspections app development and support", "High", "Personal Data", "Remote Support", "In Kingdom", 1, 1,
			[("Offshore development partner (Demo)", "App maintenance", "Outside Kingdom", 0)]),
		("Clean Shield DDoS (Demo)", "DDoS protection", "High", "None", "None", "In Kingdom", 1, 1, []),
	],
	"contracts": [
		("Government cloud hosting", 0, 1, 1, "Critical", 26, 180, 3100000, "In Kingdom", 1, 1),
		("Inspections app support", 1, 1, 0, "High", 4, 60, 780000, "Mixed", 0, 0),
	],
	"vulns": [
		("Collaboration server broken access control", "GOV-WIKI", "Critical", 10.0, "CVE-2023-22515", "Vendor Advisory", 6),
		("Portal reflected XSS on search page", "GOV-PORTAL", "Medium", 6.1, None, "Penetration Test", 22),
		("Integration bus TLS certificate expiring", "GOV-ESB", "Medium", 5.0, None, "Internal", 10),
		("Document system missing security updates", "GOV-DMS", "High", 8.8, None, "Scanner", 70),
	],
	"incidents": [
		("Credential phishing campaign against staff", "Cybersecurity", "High", 5, "Eradicated", 0, 0),
		("Permit certificate sent to the wrong applicant", "Personal Data Breach", "Low", 30, "Closed", 1, 1),
	],
	"findings": [
		("Privileged accounts not reviewed in 12 months", "High", "Assessment", "NCA-ECC-2",
			"Domain admin group includes former contractors.", "Quarterly privileged access review.", ["Remove stale admin accounts", "Schedule quarterly reviews"]),
		("Offshore partner can access citizen data", "Critical", "Audit", "KSA-PDPL",
			"Support partner outside the Kingdom has production access.", "Restrict to masked data or in-Kingdom staff.", ["Mask production data for offshore support"]),
		("Security awareness completion at 61%", "Medium", "Self-Identified", "NCA-ECC-2",
			"Training completion below target.", "Make completion a condition for system access.", ["Link training to access"]),
	],
	"processing": [
		("Permit and licence applications", "طلبات التصاريح والتراخيص", "Process permits and licences", "Public Interest",
			"Name, national ID, address, property details", 0, 1, 0, 0),
		("Inspection records", "سجلات التفتيش", "Enforce municipal regulations", "Legal Obligation", "Business owner, location, photos, violations", 0, 1, 1, 1),
	],
	"dsr": [("Citizen (Demo)", "Correction", 3), ("Business owner (Demo)", "Access", 26)],
	"policies": [
		("GOV-CYB", "Cybersecurity Policy", "سياسة الأمن السيبراني", "Cybersecurity", ["AXC-GOV-01", "AXC-GOV-02"]),
		("GOV-DAT", "Data Classification and Handling Policy", "سياسة تصنيف البيانات والتعامل معها", "Information Security", ["AXC-DAT-01", "AXC-DAT-02"]),
		("GOV-PRV", "Personal Data Protection Policy", "سياسة حماية البيانات الشخصية", "Privacy", ["AXC-PRV-01"]),
	],
	"bia": [("Permit issuance", "إصدار التصاريح", "Critical", 48, 8, 2, ["GOV-PERMIT", "GOV-ESB", "GOV-PORTAL"], 250000)],
	"raci": ("Cybersecurity governance", "حوكمة الأمن السيبراني", [
		("Approve the cybersecurity strategy", "اعتماد استراتيجية الأمن السيبراني", "Cybersecurity Director", "Governor", "Directorate Heads", "Supervisory Committee"),
		("Report incidents to the national authority", "إبلاغ الجهة الوطنية بالحوادث", "SOC Manager", "Cybersecurity Director", "Legal Affairs", "Governor"),
		("Classify data assets", "تصنيف أصول البيانات", "Data Owners", "Chief Data Officer", "Cybersecurity Director", "Directorate Heads"),
	]),
	"attack": {"Phishing and credential theft": ["T1566", "T1078"], "Distributed denial of service": ["T1498", "T1499"],
		"Web application attack (injection, XSS)": ["T1190", "T1059"]},
	"mitigations": {"AXC-OPS-05": ["M1050"], "AXC-NET-01": ["M1037"], "AXC-HR-02": ["M1017"], "AXC-OPS-04": ["M1051"]},
}

PACKS = {"non_profit": NPO, "fintech": FINTECH, "financial": FINANCE, "semi_government": SEMIGOV, "government": GOV}
