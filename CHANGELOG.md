# Changelog

## 1.3.0 — 2026-11-29

Trust and assurance release. 20 new DocTypes (79 total), 10 modules, 1 new report, 3 web pages, 2 new agent tools.

- **Trust Center**: public bilingual page with certifications (validity tracked), live framework readiness, control areas, published policy summaries and public sub-processors. NDA documents require an access request: free-mail domains blocked, NDA acceptance required, rate-limited, trusted domains auto-approved, others approved by a Trust Center Manager. Access links expire, cap downloads and log every download
- **Answer library**: approved, owned, review-dated answers in English and Arabic, linked to controls; editing an approved answer sends it back to Draft. 19 starter answers seeded as drafts
- **Customer questionnaires**: import XLSX/CSV (header row, section rows and question column detected), auto-answer by EN/AR similarity with confidence, AI drafts that use only approved answers and leave a question unanswered rather than invent, bulk approve above a confidence, and export into the customer's own file
- **Auditor portal**: time-boxed (max 6 months) access per engagement for external auditors as website users; evidence download with logging, accept/return with feedback, auditor-raised requests routed to the lead auditor
- **Acknowledgement automation**: policy audiences by role, department or designation; acknowledgements for new joiners, periodic re-acknowledgement, re-acknowledgement on a new version (previous ones marked Superseded), due dates, overdue flag and one-time manager escalation
- **Training**: courses with pass marks, renewal periods and due days; assignment to staff; mandatory courses for new joiners; completion and expiry tracking; staff see only their own records
- **Employee compliance report**: acknowledgements and training per person with a compliance percentage
- **Continuity plans and DR tests**: plan team, runbook steps and approval; DR test results compared with BIA RTO/RPO, plan last-tested result and next due date, findings raised for misses
- **Evidence ingest API**: canonical JSON results from scanners and cloud-posture tools, SCF family and NIST CSF / ISO / ECC reference resolution, explicit mappings, run de-duplication, exception suppression, severity escalation and findings via external checks; ingest log of processed, duplicate and rejected documents. Scheduled runs skip external checks
- Shared OpenAI-compatible AI client and an EN/AR similarity matcher used by questionnaires and the agent
- New roles: Trust Center Manager, GRC External Auditor, GRC Integration
- Test suite: 167 end-to-end checks and 19 permission checks

## 1.2.0 — 2026-11-22

Content and quantification release, drawing on AlphaX GRC v2.14. 5 new DocTypes (59 total), 1 new report, 1 print format.

- **Four more frameworks** with guidance: ISO 22301:2019 (36 clauses, renumbered to the 2019 structure with the 8.2.1/8.3.1/8.4.1 "General" subclauses), ISO/IEC 42001:2023 Annex A (38 controls), EU GDPR (43 articles), SAMA CSF 1.0 (36 subdomains, non-bank exclusions flagged). Eight frameworks in total, every requirement covered by AlphaX controls
- **3 new AlphaX controls**: AXC-BCM-02 business impact analysis, AXC-AI-01 AI inventory and impact assessment, AXC-AI-02 AI lifecycle evaluation and monitoring; 45 controls in total
- **Risk quantification in SAR**: GRC Loss Scenario applies FAIR factors and a seeded Monte Carlo simulation (default 10,000 years) for expected annual loss, median, P90, P95, annual loss probability and a loss-exceedance curve. Control strength can be derived from the linked risk's live control effectiveness. Treatment cost gives risk reduction and ROSI. Risks show their quantified ALE
- **Business impact analysis**: MTPD/RTO/RPO validation, impact over time, criticality, dependency mapping with automatic RTO/RPO gap detection, gap findings and a weekly dependency-gap check
- **DPIA**: necessity and proportionality, inherent and residual risk to individuals, decision with conditions, DPO sign-off, a prior-consultation flag when residual risk stays High/Critical, and RoPA status update
- **Posture snapshots**: daily history of exposure, high risks, readiness and ALE; cockpit trend sparklines and a quantified-risk card
- **KPIs alongside KRIs** with targets
- **Recent-record checks**: pass only when matching records exist within N days (e.g. a backup log every day)
- **GRC Board Pack** print format for management reviews
- Ledger events for policy publication and DPIA decisions
- Release stamping so `bench migrate` reloads every changed DocType, report and print format
- Test suite: 119 end-to-end checks; an unexpected exception now counts as a failure instead of ending the run silently


## 1.1.0 — 2026-11-22

Engine upgrade. 7 new DocTypes (54 total), 2 new reports, 5 new agent tools.

- **Finding priority (0-100)**: deterministic score from severity, exposure, data classification, evidence confidence, remediation effort and overdue status, with the formula shown on every finding; Immediate / High / Planned / Monitor bands
- **Remediation simulator**: what-if scenarios (free fixes, under SAR 5k, under SAR 25k, top 5, or any custom set) showing exposure reduction and readiness gain per framework
- **Tamper-evident decision ledger**: append-only, SHA-256 hash-chained record of findings opened/recurred/resolved/reopened, priority and risk-rating changes, control effectiveness changes, exceptions, acceptances, escalations and check state changes; one-click chain verification
- **Exceptions**: manager-approved, time-boxed (max 12 months) suppressions for automated-check violations, findings or controls, with compensating-control linkage and automatic expiry
- **Category risk appetite**: Zero / Low / Moderate / High or an explicit maximum per risk category, overriding the global appetite; seeded appetite statements
- **CVSS 3.1 calculator**: vulnerability vectors compute base score, severity and remediation SLA
- **Reproducible audit sampling**: population upload (CSV/XLSX), suggested sample size by control frequency, seeded random selection an auditor can regenerate, per-item results rolled into the test
- **Evidence pre-review**: duplicate-file detection by fingerprint, date sanity checks, and an optional AI pass (any OpenAI-compatible provider) against seven standing evidence rules; advisory only and hardened against instructions hidden in evidence
- **Control narrative maturity (0-5)**: who / what / how / when / where / evidence test with next-level guidance (EN + AR keywords)
- **Shared responsibility**: controls marked Internal, Shared or Inherited from a third party
- **Change assessment**: screening questions classify changes Routine / Adaptive / Significant, list controls and risks to reassess, flag privacy reviews and create reassessment actions
- **Tabletop exercises**: 8 scripted scenarios (ransomware, phishing, API abuse, VPN compromise, SIEM failure, PDPL breach, cloud outage, insider exfiltration); observations become findings
- **Recurring obligations and compliance calendar**: 10 seeded programme obligations, roll-forward on completion, reminders, and a 90-day calendar across 11 sources
- **Escalation**: overdue actions and findings escalate to the owner's line manager, then to GRC Managers
- High/Critical findings can only be closed by a GRC Manager or Internal Auditor, never by their owner
- Cockpit: immediate-priority, exposure index and obligations tiles; simulator, calendar and ledger in the menu
- Test suite: 86 end-to-end checks and 10 role checks


## 1.0.0 — 2026-11-22

First release of AlphaX GRC Suite.

- 47 DocTypes across 9 modules: Setup, Governance, Risk, Compliance, Monitoring, Audit, Privacy, Third Party, AI Governance
- Seeded catalogs: ISO/IEC 27001:2022 (clauses and 93 Annex A controls), NCA ECC-2:2024 (4 domains, 28 subdomains), NIST CSF 2.0 (6 functions, 22 categories), Saudi PDPL (17 obligations)
- 42-control AlphaX library with 248 cross-framework mappings covering every seeded requirement
- Residual risk engine: likelihood reduced by preventive/directive controls and impact by detective/corrective controls, capped, with audited override
- 19 built-in continuous control checks on ERPNext data, plus no-code record-count checks with relative dates (`-30d`, `-2m`)
- Automatic findings on failed checks, automatic evidence on passed checks, KRI feeds
- Policy lifecycle with versioning and per-user acknowledgement (row-level permissions)
- Assessments with control-based prefill, Statement of Applicability, gap findings
- Evidence SHA-256 fingerprints, expiry states and independent review
- Unified corrective-action tracker with second-person verification for High/Critical
- PDPL: RoPA with lawful-basis/transfer validation, 30-day DSR clock, 72-hour SDAIA breach clock with hourly escalation
- Third-party questionnaire (30 questions), scored assessments, composite vendor risk
- AI system register with risk-class screening, obligations checklist and red-team evaluation metrics
- GRC Cockpit page, workspace, 5 script reports, weekly digest email
- Agent/MCP tool surface with human-in-the-loop proposals
- Arabic translations (PO and CSV), Arabic titles on catalog records
- `verify_tree.py` structural guard, end-to-end smoke and permission test suites
