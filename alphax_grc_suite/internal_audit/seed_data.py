# Copyright (c) 2026, Neotec Integrated Solutions
# ruff: noqa: E501
"""Seed data for internal audit. GIAS summaries are AlphaX paraphrases, not IIA text."""

ROLES = ["Chief Audit Executive", "Audit Manager", "Audit QA Reviewer", "Audit Committee Member"]

RISK_FACTORS = [
	# name, arabic, category, weight, guide1, guide3, guide5, sources
	("Financial materiality", "الأهمية المالية", "Financial", 20, "Under SAR 1m a year flows through the unit", "SAR 10-50m", "Above SAR 250m or material to the financial statements", "GL, budgets, management accounts"),
	("Process complexity", "تعقيد العمليات", "Operational", 10, "Simple, stable, few hand-offs", "Several systems and teams", "Highly manual, many interfaces, heavy judgement", "Process maps, walkthroughs"),
	("Regulatory exposure", "التعرض التنظيمي", "Compliance", 15, "No specific regulator", "One regulator, routine reporting", "Licensed activity, recent regulator observations or penalties", "Licences, regulator letters, compliance register"),
	("Fraud risk", "مخاطر الاحتيال", "Fraud", 15, "Little cash or asset exposure", "Payments or inventory with some SoD", "Cash, high-value payments, weak segregation, prior fraud", "Fraud risk assessment, incidents, SoD checks"),
	("Information technology dependence", "الاعتماد على التقنية", "Information Technology", 10, "Mostly manual, no sensitive data", "ERP-dependent, internal data", "Critical systems, personal or classified data, cloud or third-party hosted", "Asset register, data classification, NCA ECC results"),
	("Change and growth", "التغيير والنمو", "Change", 10, "Stable for 2+ years", "New system or leadership in last year", "Major transformation, M&A, new market or product", "Strategy, project portfolio"),
	("Control environment and history", "بيئة الرقابة والتاريخ", "Assurance History", 10, "Clean prior audits, controls tested effective", "Some open medium findings", "Unsatisfactory opinion, repeat or overdue high findings", "Prior reports, findings register, control tests"),
	("Strategic and reputational impact", "الأثر الاستراتيجي والسمعة", "Reputational", 10, "Internal support function", "Customer-facing, moderate visibility", "Directly tied to strategic objectives or Vision 2030 commitments; high public visibility", "Strategy map, stakeholder input"),
]

# code, title, title_ar, domain, principle, level, automated_check, summary
D2, D3, D4, D5 = ("II - Ethics and Professionalism", "III - Governing the Internal Audit Function",
	"IV - Managing the Internal Audit Function", "V - Performing Internal Audit Services")
GIAS = [
	("1.1", "Honesty and Professional Courage", "الأمانة والشجاعة المهنية", D2, "1 Demonstrate Integrity", "Function", "", "Auditors are truthful and raise difficult matters even when unwelcome."),
	("1.2", "Organization's Ethical Expectations", "التوقعات الأخلاقية للمنظمة", D2, "1 Demonstrate Integrity", "Function", "", "The function knows and follows the organisation's code of conduct."),
	("1.3", "Legal and Ethical Behavior", "السلوك القانوني والأخلاقي", D2, "1 Demonstrate Integrity", "Function", "", "No participation in illegal or discreditable activity."),
	("2.1", "Individual Objectivity", "الموضوعية الفردية", D2, "2 Maintain Objectivity", "Engagement", "independence", "Each engagement member confirms they are free of conflicts for that engagement."),
	("2.2", "Safeguarding Objectivity", "حماية الموضوعية", D2, "2 Maintain Objectivity", "Function", "", "Policies prevent impairments, e.g. cooling-off before auditing areas recently managed."),
	("2.3", "Disclosing Impairments to Objectivity", "الإفصاح عن معوقات الموضوعية", D2, "2 Maintain Objectivity", "Engagement", "", "Impairments are disclosed to the CAE and, where relevant, to the board."),
	("3.1", "Competency", "الكفاءة", D2, "3 Demonstrate Competency", "Function", "", "The team collectively has the skills the plan needs."),
	("3.2", "Continuing Professional Development", "التطوير المهني المستمر", D2, "3 Demonstrate Competency", "Function", "", "Auditors maintain and grow their competence each year."),
	("4.1", "Conformance with the Global Internal Audit Standards", "الالتزام بالمعايير العالمية", D2, "4 Exercise Due Professional Care", "Function", "", "Work is planned and performed to conform with the Standards; nonconformance is disclosed."),
	("4.2", "Due Professional Care", "العناية المهنية الواجبة", D2, "4 Exercise Due Professional Care", "Engagement", "", "Effort is proportionate to complexity, risk and materiality."),
	("4.3", "Professional Skepticism", "الشك المهني", D2, "4 Exercise Due Professional Care", "Engagement", "", "Information is questioned and corroborated before relying on it."),
	("5.1", "Use of Information", "استخدام المعلومات", D2, "5 Maintain Confidentiality", "Function", "", "Information obtained is used only for audit purposes."),
	("5.2", "Protection of Information", "حماية المعلومات", D2, "5 Maintain Confidentiality", "Function", "", "Engagement records are protected according to classification and retention rules."),
	("6.1", "Internal Audit Mandate", "تفويض التدقيق الداخلي", D3, "6 Authorized by the Board", "Function", "", "The board sets the authority, role and responsibilities of internal audit."),
	("6.2", "Internal Audit Charter", "ميثاق التدقيق الداخلي", D3, "6 Authorized by the Board", "Function", "", "A board-approved charter documents the mandate and is reviewed periodically."),
	("6.3", "Board and Senior Management Support", "دعم المجلس والإدارة العليا", D3, "6 Authorized by the Board", "Function", "", "The board and management champion the function and its access."),
	("7.1", "Organizational Independence", "الاستقلال التنظيمي", D3, "7 Positioned Independently", "Function", "", "The CAE reports functionally to the board and independence is confirmed at least annually."),
	("7.2", "Chief Audit Executive Qualifications", "مؤهلات رئيس التدقيق", D3, "7 Positioned Independently", "Function", "", "The board ensures the CAE has the qualifications the role requires."),
	("8.1", "Board Interaction", "التفاعل مع المجلس", D3, "8 Overseen by the Board", "Function", "", "The CAE meets the board regularly, including privately, and reports plan, results and risks."),
	("8.2", "Resources", "الموارد", D3, "8 Overseen by the Board", "Function", "", "The board is told whether resources are sufficient to deliver the plan."),
	("8.3", "Quality", "الجودة", D3, "8 Overseen by the Board", "Function", "", "The board receives QAIP results and performance objectives."),
	("8.4", "External Quality Assessment", "التقييم الخارجي للجودة", D3, "8 Overseen by the Board", "Function", "", "An independent external assessment at least every five years, reported to the board."),
	("9.1", "Understanding Governance, Risk Management, and Control Processes", "فهم عمليات الحوكمة والمخاطر والرقابة", D4, "9 Plan Strategically", "Function", "", "The CAE understands the organisation's GRC processes to plan effectively."),
	("9.2", "Internal Audit Strategy", "استراتيجية التدقيق الداخلي", D4, "9 Plan Strategically", "Function", "", "A documented strategy aligned to the organisation's objectives."),
	("9.3", "Methodologies", "المنهجيات", D4, "9 Plan Strategically", "Function", "", "Documented methodology guides planning, fieldwork and reporting."),
	("9.4", "Internal Audit Plan", "خطة التدقيق الداخلي", D4, "9 Plan Strategically", "Function", "", "A risk-based plan, updated as risks change, approved by the board."),
	("9.5", "Coordination and Reliance", "التنسيق والاعتماد", D4, "9 Plan Strategically", "Function", "", "Coverage is coordinated with other assurance providers and reliance is justified."),
	("10.1", "Financial Resource Management", "إدارة الموارد المالية", D4, "10 Manage Resources", "Function", "", "The budget supports the plan."),
	("10.2", "Human Resource Management", "إدارة الموارد البشرية", D4, "10 Manage Resources", "Function", "", "Recruitment, development and evaluation of auditors."),
	("10.3", "Technological Resources", "الموارد التقنية", D4, "10 Manage Resources", "Function", "", "Tools and technology, including analytics and AI, support the work."),
	("11.1", "Building Relationships and Communicating with Stakeholders", "بناء العلاقات والتواصل", D4, "11 Communicate Effectively", "Function", "", "Productive relationships with management and the board."),
	("11.2", "Effective Communication", "التواصل الفعال", D4, "11 Communicate Effectively", "Function", "", "Communications are accurate, objective, clear, concise, constructive, complete and timely."),
	("11.3", "Communicating Results", "إبلاغ النتائج", D4, "11 Communicate Effectively", "Function", "", "Themes across engagements are communicated, with a conclusion where required."),
	("11.4", "Errors and Omissions", "الأخطاء والسهو", D4, "11 Communicate Effectively", "Function", "", "Significant errors in issued communications are corrected and redistributed."),
	("11.5", "Communicating the Acceptance of Risks", "الإبلاغ عن قبول المخاطر", D4, "11 Communicate Effectively", "Engagement", "risk_acceptance", "Risk accepted beyond tolerance is discussed with management and escalated to the board."),
	("12.1", "Internal Quality Assessment", "التقييم الداخلي للجودة", D4, "12 Enhance Quality", "Function", "", "Ongoing monitoring and periodic self-assessment of conformance."),
	("12.2", "Performance Measurement", "قياس الأداء", D4, "12 Enhance Quality", "Function", "", "Objectives and KPIs for the function, reported to the board."),
	("12.3", "Oversee and Improve Engagement Performance", "الإشراف على أداء المهام", D4, "12 Enhance Quality", "Engagement", "review_supervision", "Engagements are supervised and workpapers reviewed by someone other than the preparer."),
	("13.1", "Engagement Communication", "التواصل بشأن المهمة", D5, "13 Plan Engagements Effectively", "Engagement", "engagement_letter", "Objectives, scope and timing are communicated to management before fieldwork."),
	("13.2", "Engagement Risk Assessment", "تقييم مخاطر المهمة", D5, "13 Plan Engagements Effectively", "Engagement", "engagement_risks", "Risks and controls in scope are understood and assessed."),
	("13.3", "Engagement Objectives and Scope", "أهداف ونطاق المهمة", D5, "13 Plan Engagements Effectively", "Engagement", "objectives_scope", "Objectives and scope are documented and reflect the risk assessment."),
	("13.4", "Evaluation Criteria", "معايير التقييم", D5, "13 Plan Engagements Effectively", "Engagement", "criteria", "Criteria used to evaluate the area are identified and agreed where needed."),
	("13.5", "Engagement Resources", "موارد المهمة", D5, "13 Plan Engagements Effectively", "Engagement", "resources", "The team, time and budget match the engagement."),
	("13.6", "Work Program", "برنامج العمل", D5, "13 Plan Engagements Effectively", "Engagement", "work_programme", "A documented, approved work programme with assigned procedures."),
	("14.1", "Gathering Information for Analyses and Evaluation", "جمع المعلومات", D5, "14 Conduct Engagement Work", "Engagement", "", "Information is relevant, reliable and sufficient."),
	("14.2", "Analyses and Potential Engagement Findings", "التحليل والنتائج المحتملة", D5, "14 Conduct Engagement Work", "Engagement", "", "Analysis compares condition with criteria to identify potential findings."),
	("14.3", "Evaluation of Findings", "تقييم النتائج", D5, "14 Conduct Engagement Work", "Engagement", "finding_attributes", "Each finding states condition, criteria, cause and effect, and is rated for significance."),
	("14.4", "Recommendations and Action Plans", "التوصيات وخطط العمل", D5, "14 Conduct Engagement Work", "Engagement", "recommendations_actions", "Recommendations are made and management action plans agreed."),
	("14.5", "Engagement Conclusions", "استنتاجات المهمة", D5, "14 Conduct Engagement Work", "Engagement", "conclusion", "An overall engagement conclusion summarises significance of the results."),
	("14.6", "Engagement Documentation", "توثيق المهمة", D5, "14 Conduct Engagement Work", "Engagement", "documentation", "Documentation supports the conclusions and is reviewed and retained."),
	("15.1", "Final Engagement Communication", "الإبلاغ النهائي", D5, "15 Communicate Results and Monitor Action Plans", "Engagement", "final_communication", "The final communication is issued to the right recipients."),
	("15.2", "Confirming the Implementation of Recommendations or Action Plans", "متابعة تنفيذ خطط العمل", D5, "15 Communicate Results and Monitor Action Plans", "Engagement", "action_monitoring", "Action plans are monitored and closure confirmed."),
]

# title, title_ar, standard, frequency, description
OVERSIGHT = [
	("Approve the internal audit charter", "اعتماد ميثاق التدقيق الداخلي", "6.2", "Annually", "Review and approve the charter, including the mandate."),
	("Confirm organisational independence of internal audit", "تأكيد استقلالية التدقيق الداخلي", "7.1", "Annually", "CAE confirms independence; board discusses any impairment."),
	("Approve the risk-based audit plan and budget", "اعتماد خطة التدقيق والموازنة", "9.4", "Annually", "Board approves the plan, budget and significant changes during the year."),
	("Review sufficiency of internal audit resources", "مراجعة كفاية الموارد", "8.2", "Annually", "Board is told whether resources can deliver the plan."),
	("Evaluate CAE performance and qualifications", "تقييم أداء ومؤهلات رئيس التدقيق", "7.2", "Annually", "Board provides input to the CAE's performance evaluation."),
	("Receive QAIP results and performance measures", "استلام نتائج برنامج ضمان الجودة", "8.3", "Annually", "Results of internal assessments and KPIs presented to the board."),
	("External quality assessment", "التقييم الخارجي للجودة", "8.4", "Every 5 Years", "Independent assessment of conformance at least every five years."),
	("Private session with the CAE", "جلسة خاصة مع رئيس التدقيق", "8.1", "Quarterly", "Board meets the CAE without management present."),
]
