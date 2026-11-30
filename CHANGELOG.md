# Changelog

## 1.5.0 — 2026-11-30

Risk lifecycle, two more frameworks and a policy pack. 6 new DocTypes (76 in the Suite), 1 new report, 1 upgrade patch.

- **Review cadence by residual rating**: days per rating in GRC Settings (Critical 30, High 30, Medium 90, Low 180); new risks and Mark Reviewed use it; a worse residual rating pulls the next review forward
- **Risk tolerance**: global and per-category tolerance above appetite; risks above it are flagged, escalated once to the escalation role and the risk owner, and logged in the decision ledger; the flag clears when the risk comes back within tolerance
- **KRI alerts**: notify the KRI and risk owners when an indicator gets worse (Amber or Red, or Red only); reading frequency, next reading due and overdue flag; weekly reminder of overdue readings
- **Risk library** (GRC Risk Template): 30 starter risks in English and Arabic with cause, event, consequence, typical likelihood and impact, suggested controls and a suggested KRI; create a risk from an entry or fill a new risk from it
- **Emerging risks**: watch list by source (regulatory, threat intelligence, technology, market, geopolitical...), horizon, velocity, impact, trend and preparedness with a 1-100 watch priority, review reminders, and escalation into the risk register
- **Risk workshops**: facilitator, participants and candidate risks scored on the 5x5 scale or added from the library; decisions (create, merge into an existing risk, discard) applied in one step, safe to repeat
- **Frameworks**: SOC 2 Trust Services Criteria (CC, A, C, PI, P: 61 criteria) and NIST SP 800-53 Rev. 5 (20 families, 138 base controls); all 45 AlphaX controls mapped to both (59 of 61 SOC 2 criteria and 137 of 138 NIST controls covered)
- **Control Mapping Matrix** report: one row per control, one column per framework, with totals
- **Policy pack**: starter text for the 12 existing starter policies and 8 new ones (password and authentication, backup and recovery, mobile and BYOD, retention and disposal, secure development, logging and monitoring, cloud, network); only empty drafts are filled
- Upgrade patch computes tolerance, review dates (never later than the existing date) and KRI schedules for existing records
- Tests: 187 end-to-end + 19 permission checks

## 1.4.0 — 2026-11-30

The Trust module becomes its own product, **AlphaX Trust 1.0** (Frappe-only, sold and installed separately). The Suite now requires it and feeds it live GRC content.

- **Moved to AlphaX Trust**: Trust Center and its settings, certifications, trust documents, NDA access requests, answer library and customer questionnaires (9 DocTypes; 70 DocTypes remain in the Suite, 9 modules)
- **Upgrade from 1.3 in one migrate**: AlphaX Trust is installed on the site if missing; every record is copied with its name, so emailed access links, links between records and numbering continue; attachments, comments, versions, assignments and shares follow; answer-to-control links become the answer's "backing" text; Trust Center settings and the AI endpoint carry over. The 1.3 tables are left untouched as a backup and the empty GRC Trust module is removed
- **Live content on the Trust Center** through AlphaX Trust's provider hook: framework readiness, control areas with controls in operation, published policy summaries (EN/AR) and public sub-processors
- GRC Manager (full), GRC Analyst (questionnaires, answers, content) and GRC Viewer (read) get access to AlphaX Trust; the AlphaX Trust tile appears for GRC users
- Starter library answers show the AlphaX control behind them
- Agent tool `search_answer_library` now searches the AlphaX Trust library
- The auditor portal, acknowledgement automation, training, continuity/DR and evidence ingest stay in the Suite
- Tests: Suite 160 end-to-end + 19 permission checks; AlphaX Trust 37 + 13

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
