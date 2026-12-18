# Copyright (c) 2026, Neotec Integrated Solutions
"""2.8 seeds: KSA frameworks, the ECC-2 → NCNICC crosswalk, the 2026 regulatory watch and starter Insights posts.
Only what is missing is added; edits made on the site are kept."""

import frappe

from alphax_grc_suite.setup.ksa_catalogs import KSA_FRAMEWORKS, NCNICC_FROM_ECC, REG_WATCH

POSTS = [
	{"slug": "nca-private-sector-cybersecurity-controls", "category": "Regulatory Update", "date": "2026-12-01 09:00:00", "featured": 1,
		"regulator": "National Cybersecurity Authority (NCA)", "framework": "NCA-NCNICC-1", "watch": 0, "tags": "NCA, NCNICC, private sector",
		"source": REG_WATCH[0][8],
		"title": "NCA's new controls for private companies: what changes for you",
		"title_ar": "ضوابط الهيئة الوطنية للأمن السيبراني الجديدة للقطاع الخاص: ما الذي يتغير عليك",
		"summary": "Private entities that are not critical infrastructure now have their own NCA baseline, with heavier duties for large companies and a core set for SMEs.",
		"summary_ar": "أصبح للجهات الخاصة غير المصنفة بنية تحتية حساسة خط أساس خاص من الهيئة، بالتزامات أكبر للشركات الكبيرة ومجموعة أساسية للمنشآت الصغيرة والمتوسطة.",
		"content": "<p>The NCA has issued cybersecurity controls for private-sector entities that are not part of critical national infrastructure "
			"(NCNICC-1:2025). Until now most NCA controls targeted government bodies and CNI operators; this set reaches the wider private sector.</p>"
			"<h3>Two categories</h3><ul><li><b>Category A</b>: large entities, broadly more than 250 staff or revenue above SAR 200 million. "
			"Governance, defence and third-party controls are all mandatory.</li><li><b>Category B</b>: small and medium entities. A core set of defence "
			"controls is mandatory; the rest is recommended.</li></ul>"
			"<h3>What stands out</h3><ul><li>Large entities need a cybersecurity function independent of IT, led by qualified Saudi nationals, plus an "
			"independent audit and an NCA-licensed managed SOC.</li><li>Every category needs MFA for remote access, email filtering with SPF, DKIM and DMARC, "
			"firewalls, encryption, tested backups, patching, event logging and incident reporting to NCA.</li><li>Cloud contracts must cover data "
			"classification, tenant separation and getting your data back when the service ends.</li></ul>"
			"<h3>What to do now</h3><p>Work out your category, run a gap assessment and fix the mandatory defence controls first. NCA can assess at any "
			"time, so compliance has to be continuous. In AlphaX GRC, start an assessment on the NCNICC framework, or carry your ECC-2 results across "
			"with the built-in crosswalk.</p>",
		"content_ar": "<p>أصدرت الهيئة الوطنية للأمن السيبراني ضوابط للجهات الخاصة غير المصنفة بنية تحتية وطنية حساسة (NCNICC-1:2025). "
			"كانت أغلب ضوابط الهيئة موجهة للجهات الحكومية ومشغلي البنية الحساسة، وتمتد هذه الضوابط الآن إلى القطاع الخاص الأوسع.</p>"
			"<h3>فئتان</h3><ul><li><b>الفئة (أ)</b>: الجهات الكبيرة، أي أكثر من 250 موظفاً أو إيرادات تتجاوز 200 مليون ريال تقريباً. ضوابط الحوكمة "
			"والتعزيز والأطراف الخارجية كلها إلزامية.</li><li><b>الفئة (ب)</b>: المنشآت الصغيرة والمتوسطة. مجموعة أساسية من ضوابط التعزيز إلزامية والباقي موصى به.</li></ul>"
			"<h3>أبرز ما فيها</h3><ul><li>تحتاج الجهات الكبيرة وحدة أمن سيبراني مستقلة عن تقنية المعلومات يقودها مواطنون مؤهلون، مع تدقيق مستقل ومركز عمليات أمنية مُدار ومرخص من الهيئة.</li>"
			"<li>تحتاج كل الفئات التحقق متعدد العوامل للوصول عن بعد، وتصفية البريد مع SPF وDKIM وDMARC، والجدران النارية، والتشفير، ونسخاً احتياطية مختبرة، "
			"والتحديثات، وتفعيل السجلات، والإبلاغ عن الحوادث للهيئة.</li><li>يجب أن تغطي عقود الحوسبة السحابية تصنيف البيانات وفصل البيئات واستعادة بياناتك عند انتهاء الخدمة.</li></ul>"
			"<h3>ماذا تفعل الآن</h3><p>حدد فئتك، وأجرِ تقييم فجوات، وابدأ بضوابط التعزيز الإلزامية. يمكن للهيئة التقييم في أي وقت، فالامتثال يجب أن يكون مستمراً. "
			"في ألفاإكس للحوكمة ابدأ تقييماً على إطار NCNICC، أو انقل نتائج ECC-2 عبر الربط الجاهز بين الإطارين.</p>"},
	{"slug": "pdpl-draft-amendments-2026", "category": "Regulatory Update", "date": "2026-11-20 09:00:00", "featured": 0,
		"regulator": "Saudi Data & AI Authority (SDAIA)", "framework": "KSA-PDPL", "watch": 2, "tags": "PDPL, SDAIA, privacy", "source": REG_WATCH[2][8],
		"title": "Draft PDPL amendments: storage in the Kingdom, registration and faster answers to SDAIA",
		"title_ar": "مسودة تعديلات نظام حماية البيانات: التخزين داخل المملكة والتسجيل وسرعة الرد على سدايا",
		"summary": "SDAIA's October 2026 consultation proposes a general in-Kingdom storage rule, wider registration and a 20-business-day deadline for SDAIA requests. It is still draft.",
		"summary_ar": "تقترح مشاورة سدايا في أكتوبر 2026 قاعدة عامة للتخزين داخل المملكة وتوسيع التسجيل ومهلة 20 يوم عمل للرد على طلبات سدايا. ما زالت مسودة.",
		"content": "<p>On 6 October 2026 SDAIA opened a consultation on amendments to the PDPL Implementing Regulations. It closed on 5 November 2026. "
			"Nothing has changed yet, but the direction is clear.</p><h3>Main proposals</h3><ul>"
			"<li><b>Storage in the Kingdom</b>: controllers would store personal data inside KSA, while transfers abroad stay possible under the existing transfer rules.</li>"
			"<li><b>Registration</b>: more controllers would have to register on SDAIA's platform, which also hosts breach notification and impact-assessment services.</li>"
			"<li><b>SDAIA requests</b>: a 20-business-day period to respond to SDAIA requests and complaints.</li>"
			"<li><b>Emerging technology</b>: processing with emerging technologies would trigger an impact assessment.</li></ul>"
			"<h3>Already in force</h3><p>Enforcement is active and SDAIA has been sending compliance verification forms to registered controllers since July 2026.</p>"
			"<h3>What to do now</h3><ul><li>Map where personal data is stored and which flows leave the Kingdom.</li><li>Check whether you would need to register.</li>"
			"<li>Make sure you can answer a regulator request within four weeks.</li><li>Keep the processing register and DPIAs current.</li></ul>",
		"content_ar": "<p>في 6 أكتوبر 2026 أطلقت سدايا مشاورة على تعديلات اللائحة التنفيذية لنظام حماية البيانات الشخصية، وأُغلقت في 5 نوفمبر 2026. "
			"لم يتغير شيء بعد، لكن الاتجاه واضح.</p><h3>أهم المقترحات</h3><ul>"
			"<li><b>التخزين داخل المملكة</b>: تخزن جهات التحكم البيانات الشخصية داخل المملكة، مع بقاء النقل للخارج ممكناً وفق قواعد النقل الحالية.</li>"
			"<li><b>التسجيل</b>: توسيع نطاق جهات التحكم الملزمة بالتسجيل في منصة سدايا التي تقدم أيضاً خدمات الإبلاغ عن التسرب وتقييم الأثر.</li>"
			"<li><b>طلبات سدايا</b>: مهلة 20 يوم عمل للرد على طلبات سدايا وشكاواها.</li>"
			"<li><b>التقنيات الناشئة</b>: المعالجة بالتقنيات الناشئة تستلزم تقييم أثر.</li></ul>"
			"<h3>النافذ حالياً</h3><p>التطبيق الرقابي قائم، وترسل سدايا نماذج التحقق من الامتثال لجهات التحكم المسجلة منذ يوليو 2026.</p>"
			"<h3>ماذا تفعل الآن</h3><ul><li>حدد أماكن تخزين البيانات الشخصية وما يخرج منها خارج المملكة.</li><li>تحقق هل ستحتاج إلى التسجيل.</li>"
			"<li>تأكد أنك تستطيع الرد على طلب الجهة خلال أربعة أسابيع.</li><li>حدّث سجل أنشطة المعالجة وتقييمات الأثر.</li></ul>"},
	{"slug": "saudi-ai-risk-management-framework", "category": "Regulatory Update", "date": "2026-11-10 09:00:00", "featured": 0,
		"regulator": "Saudi Data & AI Authority (SDAIA)", "framework": "SDAIA-AI", "watch": 4, "tags": "AI, SDAIA, ISO 42001", "source": REG_WATCH[4][8],
		"title": "AI governance in Saudi Arabia moves from principles to supervision",
		"title_ar": "حوكمة الذكاء الاصطناعي في المملكة تنتقل من المبادئ إلى الإشراف",
		"summary": "SDAIA launched a National AI Risk Management Framework in July 2026 and in November consulted on a Responsible AI Policy with mandatory rules.",
		"summary_ar": "أطلقت سدايا الإطار الوطني لإدارة مخاطر الذكاء الاصطناعي في يوليو 2026، وطرحت في نوفمبر مسودة سياسة للذكاء الاصطناعي المسؤول بقواعد إلزامية.",
		"content": "<p>SDAIA's National AI Risk Management Framework gives government and private entities one method to identify, assess, treat and monitor AI risk. "
			"It builds on the seven national AI ethics principles: integrity and fairness, privacy and security, humanity, social and environmental benefit, "
			"reliability and safety, transparency and explainability, and accountability.</p><p>A draft Responsible AI Policy would go further, turning "
			"guidance into obligations, phased in from high-risk sectors and large companies.</p><h3>What to do now</h3><ul><li>Keep an inventory of the AI "
			"systems you build or buy, with an owner and a risk level.</li><li>Assess risk before deployment and keep a human in the loop where outcomes "
			"affect people.</li><li>Write rules for generative AI use, including what data may be entered.</li></ul><p>AlphaX GRC includes the SDAIA "
			"principles as a framework next to ISO 42001, and its AI register tracks systems, owners and reviews.</p>",
		"content_ar": "<p>يقدم الإطار الوطني لإدارة مخاطر الذكاء الاصطناعي من سدايا للجهات الحكومية والخاصة منهجية واحدة لتحديد مخاطر الذكاء الاصطناعي وتقييمها ومعالجتها ومراقبتها. "
			"ويقوم على مبادئ أخلاقيات الذكاء الاصطناعي السبعة: النزاهة والإنصاف، والخصوصية والأمن، والإنسانية، والمنافع الاجتماعية والبيئية، والموثوقية والسلامة، "
			"والشفافية وقابلية التفسير، والمساءلة والمسؤولية.</p><p>وتذهب مسودة سياسة الذكاء الاصطناعي المسؤول أبعد، إذ تحوّل التوجيهات إلى التزامات تُطبق تدريجياً بدءاً بالقطاعات عالية المخاطر والشركات الكبيرة.</p>"
			"<h3>ماذا تفعل الآن</h3><ul><li>احتفظ بسجل لأنظمة الذكاء الاصطناعي التي تطورها أو تشتريها مع مالك ومستوى خطر لكل منها.</li>"
			"<li>قيّم المخاطر قبل التشغيل وأبقِ الإشراف البشري حيث تمس النتائج الأشخاص.</li><li>ضع قواعد لاستخدام الذكاء الاصطناعي التوليدي تشمل البيانات المسموح إدخالها.</li></ul>"
			"<p>يتضمن ألفاإكس للحوكمة مبادئ سدايا إطاراً إلى جانب ISO 42001، ويتابع سجل الذكاء الاصطناعي فيه الأنظمة ومالكيها ومراجعاتها.</p>"},
	{"slug": "nca-national-cybersecurity-risk-framework", "category": "Regulatory Update", "date": "2026-10-28 09:00:00", "featured": 0,
		"regulator": "National Cybersecurity Authority (NCA)", "framework": "NCA-NFCRM", "watch": 1, "tags": "NCA, risk management", "source": REG_WATCH[1][8],
		"title": "NCA's national framework for cybersecurity risk management",
		"title_ar": "الإطار الوطني لإدارة مخاطر الأمن السيبراني من الهيئة",
		"summary": "NCA now publishes a reference method for managing cybersecurity risk at entity and national level. Check that your methodology and register line up.",
		"summary_ar": "تنشر الهيئة الآن منهجية مرجعية لإدارة مخاطر الأمن السيبراني على مستوى الجهة والمستوى الوطني. تأكد من توافق منهجيتك وسجلك.",
		"content": "<p>The National Framework for Cybersecurity Risk Management sets out how entities under NCA supervision should manage cyber risk, "
			"and how that risk rolls up to a national view.</p><h3>How to align</h3><ul><li>Name who owns cybersecurity risk and how it reaches leadership.</li>"
			"<li>Use one approved method to rate likelihood and impact, and compare results with your appetite.</li><li>Track treatment with owners and dates, "
			"and monitor indicators.</li><li>Keep records so you can show the process works.</li></ul><p>In AlphaX GRC the framework is available as a "
			"checklist, and the risk register, appetite, KRIs and treatment actions already cover each step.</p>",
		"content_ar": "<p>يحدد الإطار الوطني لإدارة مخاطر الأمن السيبراني كيف تدير الجهات الخاضعة لإشراف الهيئة مخاطرها السيبرانية، وكيف تُجمع هذه المخاطر في رؤية وطنية.</p>"
			"<h3>كيف تتوافق</h3><ul><li>حدد مالك المخاطر السيبرانية وطريقة وصولها إلى القيادة.</li><li>استخدم منهجية معتمدة واحدة لتقدير الاحتمال والأثر وقارن النتائج بمستوى تقبل المخاطر.</li>"
			"<li>تابع المعالجة بمالكين وتواريخ وراقب المؤشرات.</li><li>احتفظ بالسجلات لتثبت أن العملية تعمل.</li></ul>"
			"<p>في ألفاإكس للحوكمة يتوفر الإطار قائمة تحقق، ويغطي سجل المخاطر ومستوى التقبل والمؤشرات وإجراءات المعالجة كل خطوة فيه.</p>"},
	{"slug": "reuse-ecc-for-ncnicc", "category": "Guide", "date": "2026-12-08 09:00:00", "featured": 0,
		"regulator": "National Cybersecurity Authority (NCA)", "framework": "NCA-NCNICC-1", "watch": None, "tags": "ECC, NCNICC, crosswalk", "source": None,
		"title": "Already working on ECC-2? Reuse it for the new private-sector controls",
		"title_ar": "تعمل على ضوابط ECC-2؟ استفد منها في ضوابط القطاع الخاص الجديدة",
		"summary": "The new private-sector controls follow the ECC structure. A crosswalk carries your ECC-2 answers across so you only assess what is new.",
		"summary_ar": "تتبع ضوابط القطاع الخاص الجديدة هيكل الضوابط الأساسية. ينقل الربط بين الإطارين إجاباتك في ECC-2 فلا تقيّم إلا الجديد.",
		"content": "<p>NCNICC uses the same building blocks as ECC: governance, defence, and third-party and cloud security. If you have an ECC-2 assessment, "
			"most of the work is done.</p><h3>Three steps in AlphaX GRC</h3><ol><li>Open <b>Framework Crosswalks</b> and pick <i>ECC-2 to NCNICC</i>.</li>"
			"<li>Choose <b>Project an Assessment</b> and select your ECC-2 assessment. Fully matching items carry their result; partial matches come across "
			"as partially implemented with a note.</li><li>Review the items marked with your entity category and close the gaps.</li></ol>"
			"<p>Answers already entered are never overwritten unless you choose to.</p>",
		"content_ar": "<p>تستخدم ضوابط القطاع الخاص الجديدة اللبنات نفسها في الضوابط الأساسية: الحوكمة والتعزيز وأمن الأطراف الخارجية والحوسبة السحابية. إن كان لديك تقييم ECC-2 فأغلب العمل منجز.</p>"
			"<h3>ثلاث خطوات في ألفاإكس للحوكمة</h3><ol><li>افتح <b>ربط الأطر</b> واختر <i>من ECC-2 إلى NCNICC</i>.</li><li>اختر <b>إسقاط تقييم</b> وحدد تقييم ECC-2. "
			"البنود المطابقة تماماً تنتقل بنتيجتها، والمطابقة جزئياً تنتقل مطبقة جزئياً مع ملاحظة.</li><li>راجع البنود الخاصة بفئة جهتك وأغلق الفجوات.</li></ol>"
			"<p>لا تُستبدل الإجابات المدخلة مسبقاً إلا إذا اخترت ذلك.</p>"},
	{"slug": "alphax-grc-2-8", "category": "Product Update", "date": "2026-12-18 09:00:00", "featured": 0,
		"regulator": None, "framework": None, "watch": None, "tags": "release", "source": None,
		"title": "AlphaX GRC 2.8: 14 more Saudi frameworks and a regulatory watch",
		"title_ar": "ألفاإكس للحوكمة 2.8: أربعة عشر إطاراً سعودياً إضافياً ومتابعة تنظيمية",
		"summary": "New NCA, SAMA, SDAIA, NDMO, CST and DGA requirement sets, a crosswalk from ECC-2, and this Insights page for regular updates.",
		"summary_ar": "مجموعات متطلبات جديدة من الهيئة الوطنية للأمن السيبراني والبنك المركزي وسدايا ومكتب إدارة البيانات وهيئة الاتصالات وهيئة الحكومة الرقمية، وربط من ECC-2، وصفحة الرؤى هذه للتحديثات المنتظمة.",
		"content": "<p>Version 2.8 adds requirement sets for NCA's private-sector, cloud, data, OT and critical-systems controls and its risk framework; SAMA's "
			"business continuity, IT governance, counter-fraud and cyber resilience requirements; the national data management standards; SDAIA's AI principles "
			"and risk framework; CST's cloud regulations; and DGA's risk controls.</p><p>The regulatory watch starts with this year's changes, and every "
			"change can become an Insights post in one click.</p>",
		"content_ar": "<p>يضيف الإصدار 2.8 مجموعات متطلبات لضوابط الهيئة الوطنية للأمن السيبراني للقطاع الخاص والحوسبة السحابية والبيانات والأنظمة التشغيلية والأنظمة الحساسة وإطار المخاطر؛ "
			"ومتطلبات البنك المركزي لاستمرارية الأعمال وحوكمة تقنية المعلومات ومكافحة الاحتيال والصمود السيبراني؛ ومعايير إدارة البيانات الوطنية؛ ومبادئ سدايا وإطار مخاطر الذكاء الاصطناعي؛ "
			"وتنظيمات الحوسبة السحابية من هيئة الاتصالات؛ وضوابط المخاطر من هيئة الحكومة الرقمية.</p><p>تبدأ المتابعة التنظيمية بتغييرات هذا العام، ويمكن تحويل أي تغيير إلى مقال في الرؤى بنقرة واحدة.</p>"},
]


def seed_frameworks():
	from alphax_grc_suite.grc_governance.doctype.grc_requirement.grc_requirement import requirement_name

	for fw in KSA_FRAMEWORKS:
		code = fw["framework_code"]
		if not frappe.db.exists("GRC Framework", code):
			frappe.get_doc({"doctype": "GRC Framework", "is_active": 1, **{k: v for k, v in fw.items() if k != "requirements"}}).insert(ignore_permissions=True)
		for seq, (ref, title, level, is_group, parent, desc, title_ar) in enumerate(fw["requirements"], start=1):
			name = requirement_name(code, ref)
			if frappe.db.exists("GRC Requirement", name):
				continue
			frappe.get_doc({"doctype": "GRC Requirement", "framework": code, "ref_id": ref, "title": title, "title_ar": title_ar, "level": level,
				"is_group": is_group, "sequence": seq, "description": desc or None, "theme": parent or ref,
				"parent_requirement": requirement_name(code, parent) if parent else None}).insert(ignore_permissions=True)
		frappe.db.set_value("GRC Framework", code, "requirement_count",
			frappe.db.count("GRC Requirement", {"framework": code, "is_group": 0}), update_modified=False)


def seed_crosswalk():
	from alphax_grc_suite.grc_governance.doctype.grc_requirement.grc_requirement import requirement_name

	title = "ECC-2 to NCNICC (AlphaX)"
	if frappe.db.exists("GRC Requirement Mapping Set", {"title": title}) or not frappe.db.exists("GRC Framework", "NCA-ECC-2"):
		return
	rows = []
	for s, t, rel in NCNICC_FROM_ECC:
		sn, tn = requirement_name("NCA-ECC-2", s), requirement_name("NCA-NCNICC-1", t)
		if frappe.db.exists("GRC Requirement", sn) and frappe.db.exists("GRC Requirement", tn):
			rows.append({"source_requirement": sn, "target_requirement": tn, "relationship": rel, "origin": "Imported",
				"rationale": "Same subdomain in both control sets" if rel == "Equal" else "Overlapping scope; confirm the remainder"})
	frappe.get_doc({"doctype": "GRC Requirement Mapping Set", "title": title, "source_framework": "NCA-ECC-2", "target_framework": "NCA-NCNICC-1",
		"is_active": 1, "provenance": "AlphaX subdomain-level mapping, 2.8", "mappings": rows}).insert(ignore_permissions=True)


def seed_watch():
	out = []
	for title, ar, reg, ctype, impact, pub, eff, summary, url in REG_WATCH:
		name = frappe.db.get_value("GRC Regulatory Change", {"title": title})
		if not name:
			name = frappe.get_doc({"doctype": "GRC Regulatory Change", "title": title, "title_ar": ar, "regulator": reg, "change_type": ctype,
				"impact_level": impact, "status": "New", "published_on": pub, "effective_on": eff, "summary": summary,
				"source_url": url}).insert(ignore_permissions=True).name
		out.append(name)
	return out


def seed_posts(watch):
	for p in POSTS:
		if frappe.db.exists("GRC Insight Post", {"route_slug": p["slug"]}):
			continue
		frappe.get_doc({"doctype": "GRC Insight Post", "title": p["title"], "title_ar": p["title_ar"], "route_slug": p["slug"],
			"category": p["category"], "tags": p["tags"], "status": "Published", "publish_on": p["date"], "published_on": p["date"],
			"featured": p["featured"], "author": "Administrator", "author_name": "AlphaX GRC team", "summary": p["summary"],
			"summary_ar": p["summary_ar"], "content": p["content"], "content_ar": p["content_ar"], "regulator": p["regulator"],
			"source_url": p["source"], "framework": p["framework"] if p["framework"] and frappe.db.exists("GRC Framework", p["framework"]) else None,
			"regulatory_change": watch[p["watch"]] if p["watch"] is not None and p["watch"] < len(watch) else None,
			"cta_label": "Book a demo" if p["category"] != "Regulatory Update" else None,
			"cta_url": "/alphax-grc#demo" if p["category"] != "Regulatory Update" else None}).insert(ignore_permissions=True)


def seed_v28():
	seed_frameworks()
	seed_crosswalk()
	watch = seed_watch()
	seed_posts(watch)
