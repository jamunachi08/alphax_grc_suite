# GRC Suite (white-label)

Ships as **Rasekh GRC / راسخ للحوكمة** by default. Every customer can rename it.

Governance, risk, compliance, audit, privacy, third-party and AI governance for **ERP versions 15 and 16**, built for KSA and GCC organisations.

## AI automations (2.13)

AI that works by itself: when an incident, risk, third party, data subject request, exception, finding, alert or failed check is created or changes, or on a schedule, an automation runs an AI skill and leaves a suggestion on the record. People accept or reject it field by field, and the automation learns from those decisions. Twelve automations come built in; add your own in **AI Automations** and watch them in the **AI Automation Centre**. Nothing runs until an AI provider is set up in GRC Settings.

## AI protection and quality (2.14)

Every AI call is protected: personal data (Saudi IDs, Iqama numbers, IBANs, mobiles, e-mails, cards) is masked before it leaves for a provider outside the Kingdom and restored in the answer; secrets are always masked; record text is treated as data, and attempts to instruct the AI are flagged and never auto-applied. A failing provider is paused and the next allowed one answers. Test sets check a skill or a new provider before you trust it, routes can require a pass, and reviewers' decisions become test cases automatically. With Neotec AI on the same site, GRC can send its AI calls through Neotec AI and offer its tools to Neotec AI coworkers.

## White-label

Open **GRC Settings → Brand**. Set the product name (English and Arabic), tagline, logo, browser icon, company name, city, contact details and two colours. The new brand shows up straight away on:

- the desk workspace title and the cockpit
- the product website at `/grc` (the old `/alphax-grc` address redirects there)
- the Insights blog, the Trust Center, reports and e-mail footers

To show a "powered by" line, turn it on in the same tab.

The python package is still `alphax_grc_suite`, so installs and upgrades keep working. Control codes such as `AXC-…` are internal IDs and are not shown as a brand.

**Publisher:** Neotec Integrated Solutions · **Version:** 2.14.0 · **Licence:** Commercial

2.0 is the master app: it replaces GRC Suite, GRC Pathway and GRC Suite AI, and adds a full internal audit lifecycle (universe → plan → engagement → fieldwork → report → follow-up → monitoring → QA → audit committee) with an AI assistant that only ever produces drafts for an auditor to accept.

---

## Arabic and right-to-left

The whole app is translated into Arabic. Each user picks a language in **My Settings → Language** (English or العربية); to make Arabic the default for new users, set **System Settings → Language** to Arabic. Desk pages, forms, reports, the Cockpit, the Process Map and print formats switch to right-to-left automatically. The public product page at `/grc` has its own English / العربية switch, and `/grc?lang=ar` opens it in Arabic.

## What's in the box

| Area | What it does |
|---|---|
| **Governance** | Framework library: ISO 27001:2022, NCA ECC-2:2024, NIST CSF 2.0, Saudi PDPL, ISO 22301:2019, ISO/IEC 42001:2023, EU GDPR and SAMA CSF 1.0 seeded; import any other. An internal **control library** of 45 AlphaX controls covering every seeded requirement, so you implement a control once and get credit everywhere. Versioned **policies** with review → approve → publish workflow and staff acknowledgement campaigns. |
| **Risk** | Asset register with CIA ratings, KSA data classification (Public / Restricted / Secret / Top Secret) and automatic **data-residency** flags. Threat catalogue (35 threats). Risk register on a configurable 5×5 matrix: preventive controls reduce likelihood and detective/corrective controls reduce impact, so residual risk is calculated and explainable. Appetite, formal time-limited **risk acceptance** with segregation of duties, and KRIs with thresholds. |
| **Compliance** | Assessments that load every requirement of a framework and suggest a status from your mapped controls. Statement of Applicability, gap findings in one click, evidence with **SHA-256 integrity fingerprint**, expiry tracking and independent review. PBC evidence requests and control testing (design and operating effectiveness) that update the control automatically. |
| **Continuous monitoring** | 19 built-in automated checks run on live ERP data on a schedule: dormant users, privileged users, leavers still enabled, 2FA, password policy, session timeout, **segregation of duties** on POs, payments and journals, duplicate supplier invoices, weekend journals, back-dated postings, supplier bank-detail changes, data residency, vendors without DPA, expired evidence and more. Failures raise findings; passes file evidence; results feed KRIs. You can add no-code "Record Count" checks on any DocType. |
| **Audit** | Annual audit plan → engagements → findings (condition / criteria / cause / effect) → unified corrective-action tracker with verification by a second person. ISO 27001 clause 9.3 management reviews with automatically collected inputs. |
| **Privacy (Saudi PDPL)** | Records of processing (RoPA) with lawful-basis and transfer-mechanism validation and automatic impact-assessment flags. Data subject requests with a 30-day clock. Incident register with a **72-hour SDAIA notification countdown**, NCA notification tracking and hourly escalation. |
| **Third-party risk** | Vendor register linked to the ERP Supplier, inherent tiering, a 30-question security & privacy questionnaire, scored assessments and a composite residual vendor risk. |
| **AI governance** | AI system register with use-case screening into Prohibited / High / Limited / Minimal classes, an obligations checklist (EU AI Act tiers and SDAIA AI ethics principles, plus PDPL when personal data is used), and red-team evaluation records (attack success rate, false refusal rate, per-category results) with pass/conditional/fail thresholds. |
| **Cockpit** | One page with 12 KPIs, inherent/residual heat map with appetite overlay, per-framework readiness score (assessment, evidence, findings, policy health), top risks, check status with "Run now", and incident notification clocks. |
| **Decision engine (1.1)** | Deterministic finding priority (0-100) with its formula on every record, remediation what-if simulator, tamper-evident hash-chained decision ledger, time-boxed exceptions that suppress known check violations, per-category risk appetite, CVSS 3.1 calculator, reproducible audit sampling, evidence pre-review (duplicate files, dates, optional AI), control narrative maturity scoring, change assessments, tabletop exercises, recurring obligations with a compliance calendar, and two-level escalation. |
| **Quantification & resilience (1.2)** | FAIR + Monte Carlo loss scenarios in SAR (expected annual loss, P90/P95, loss-exceedance curve, ROSI), business impact analysis with dependency-gap detection, DPIA with prior-consultation flag, daily posture snapshots with cockpit trends, KPIs, recent-record checks and a board-pack print format. |
| **Internal audit (2.0)** | Audit universe tree with weighted, evidence-cited risk factors, assurance map and rotation; risk-based annual or multi-year plans generated from the universe with rationale, capacity and change control; engagement set-up with a launch checkpoint (objectives, scope, criteria, risks, independent team, letter, CAE approval); work programme and evidence requests built from controls; statistical sampling; workpapers with completeness QA, review notes and locked sign-off; full-population ERP analytics (exceptions, duplicates, weekend postings, round amounts, Benford); reports with manager review, CAE approval and issue; follow-up that closes only on verified evidence; monitoring alerts investigated and classified; control self-assessments; GIAS 2024 QA with 15 automated engagement tests; audit committee pack from live data with board-oversight tracking. **2.12.1:** draft observations raised automatically from exceptions and inadequate designs (AI-written when configured), and an Internal Audit Dashboard with an AI briefing for the CAE. |
| **AI assistant (2.0)** | Provider-agnostic gateway (OpenAI-compatible incl. Gemini/Ollama/vLLM, Anthropic, Azure OpenAI) with data-classification ceilings and routing (e.g. Confidential → in-Kingdom model); 25 editable skills across the audit lifecycle; every call logged with the auditor's accept/edit/reject decision. |
| **Consulting & KSA packs (2.0)** | Client profiles, phased consulting engagements (NCA, Aramco CCC, PDPL, GDPR), project plans on the KSA working week, implementation tasks, timesheets, KPIs, board reports, questionnaire library; Aramco SACS-002, SAMA CSF (36 sub-domains, 108 deliverables, waivers), NCA ECC documents, tool mappings, review calendar and template libraries; evidence rules, 83-policy global library, ISMS document register. |
| **Trust & assurance** | Provided by the optional **AlphaX Trust** app (when installed): public bilingual Trust Center, NDA document access, answer library and customer questionnaire automation. The Suite feeds the Trust Center live framework readiness, control areas with controls in operation, policies marked "Show on Trust Center" and third parties marked as public sub-processors; GRC Managers, Analysts and Viewers get access to AlphaX Trust records. The **auditor portal** (`/audit-portal`) stays in the Suite: external auditors get scoped, time-limited, logged evidence download, accept/return with feedback and auditor-raised requests. |
| **Risk lifecycle (1.5)** | Review dates follow the residual rating (Critical and High 30 days, Medium 90, Low 180), a worse rating pulls the review forward. **Tolerance** above appetite, globally or per category, with one-time escalation to a role. **KRI alerts** when an indicator turns Amber or Red, reading frequency and overdue readings. **Risk library** of 30 starter risks with suggested controls and KRIs. **Emerging risks** watch list scored by impact, velocity, proximity and trend, escalated into the register in one step. **Risk workshops**: participants, candidate risks scored on the 5x5 scale or pulled from the library, then created, merged or discarded in one step. |
| **Frameworks & policies (1.5)** | **SOC 2** Trust Services Criteria (61 criteria) and **NIST SP 800-53 Rev. 5** (20 families, 138 base controls) with the AlphaX controls mapped to both. **Control Mapping Matrix** report: each control against every framework. **Policy pack**: starter text for 20 policies and standards, written into empty drafts only. |
| **Workforce & resilience (1.3)** | Policy **audiences** (role / department / designation), automatic acknowledgements for new joiners, periodic and new-version re-acknowledgement, due dates and manager escalation. **Training** courses and records with pass marks and renewals; employee compliance report. **Continuity plans** with teams and runbook steps, and **DR tests** that compare achieved RTO/RPO with BIA targets and raise findings. |
| **Evidence ingest (1.3)** | `api.ingest.findings` accepts scanner and cloud-posture results in a canonical JSON shape, maps SCF / NIST CSF / ISO / ECC references to AlphaX controls (28 SCF families seeded; add your own), de-duplicates runs, applies exceptions, and turns failures into findings through external checks. |
| **AI assistant ready** | `alphax_grc_suite.api.agent` publishes 19 tools with JSON schemas for an MCP bridge or any assistant. Write tools are two-step: they return a diff and a one-time token, and nothing changes until the user approves. |
| **Dashboards and studio (2.5)** | Framework Dashboard for every framework, Consultant Cockpit, NCA Templates Library, Aramco CCC dashboard, Annual Audit Calendar with plan roll-forward, Project Gantt, Report Studio with 12 ready-made reports, KPI Dashboard; reports for assets, ITGC progress, AI usage and continuous monitoring; policy categories; Aramco certificate and third-party reminders. |
| **Assurance and threat intelligence (2.6)** | Quality Scan with 51 consistency rules; framework crosswalks that project an assessment onto another framework; assessment campaigns across companies, entities or clients; requirement assignment with a My Requirements page; graded audit results; known-exploited and EPSS vulnerability prioritisation (P1 to P4); MITRE ATT&CK® catalogue with a coverage matrix; six guided journeys (NCA ECC-2, SAMA CSF, PDPL, ISO 27001, ISO 22301, internal audit); RACI matrices; ISO context, interested parties and objectives; third-party contracts, fourth parties and an outsourcing register. |
| **Insights and KSA coverage (2.8)** | Bilingual blog with scheduled publishing at /grc-insights and a latest-posts strip on the product page; posts drafted from regulatory changes or by AI; 14 more Saudi requirement sets (NCA NCNICC, CCC, DCC, OTCC, CSCC, risk framework; SAMA BCM, IT governance, counter-fraud, cyber resilience; NDMO; SDAIA AI; CST cloud; DGA risk); ECC-2 → NCNICC crosswalk; 2026 regulatory watch. |
| **Regulatory change management (2.9)** | One requirement per circular is the master record. It runs from Received to Assessment, Design, Delivery, Validation, Approval, Released, Monitoring and certified Closed, and each step has a gate checked on the server. Applicability is set by legal entity, department, product and channel, and Not Applicable needs a rationale plus a compliance head's approval. The impact assessment covers 10 dimensions. Obligations are captured per clause and mapped to controls, and AI can propose them from the circular PDF in Arabic or English for a person to confirm. Changes are tracked as tickets, change requests (CAB) and core banking parameters. Tests need maker-checker sign-off, and department concurrence comes from templates, with only the named approver able to decide. Evidence counts only when someone other than its collector verified it. Scheduled monitoring runs reopen the requirement if one fails, and the compliance head certifies closure (not the owner). Every step goes to an append-only audit trail. Also included: a regulator submission tracker with receipts, a Clause Traceability report from clause to evidence, an ageing report, cockpit KPIs, and seeded KSA regulators (SAMA, CMA, IA, NCA, SDAIA, SAFIU, ZATCA, CST, MC, Shariah board) with four concurrence templates. |
| **Enterprise and agentic (2.10)** | **Evidence connectors**: 21 systems plus a generic REST connector, with 46 ready checks mapped to Suite controls. The systems are Microsoft Entra ID, Microsoft 365 and Intune, Defender for Endpoint, Azure, Sentinel, AWS, Google Workspace, Google Cloud, Active Directory, Okta, Cloudflare, GitHub, GitLab, Jira, ServiceNow, CrowdStrike, SentinelOne, Tenable, FortiGate, KnowBe4 and Jamf. Supported sign-ins are OAuth2, API tokens, basic auth, AWS Signature V4, Google service accounts and LDAP, and results flow through checks, findings, evidence and the ledger. **AI agents** cover four jobs (evidence collector, control monitor, owner chaser, remediation planner). Each has three autonomy levels, an action limit, approval of record-creating steps, a global pause and a full step log. **Identity security**: enforced two-factor sign-in for GRC roles and single sign-on with Entra ID, Okta or Google. **Saudi circular scanner** turns regulator pages and feeds into regulatory watch items, with AI triage. **Board portal**: boards and committees, meetings, agendas, board packs with live GRC figures, quorum, minutes, action items, and resolutions with voting and conflict of interest. **ESG reports** use 32 metrics, prior-year comparison and maker-checker approval. **PDPL consent** has purposes, versioned wording, immutable records, an expiry job and an API. **AI agent register** records every agent in use. **Trust Center** is back inside the Suite. |

Bilingual EN/AR: Arabic titles on every master and catalog record, plus `locale/ar.po` and `translations/ar.csv`.

MITRE ATT&CK® content: © The MITRE Corporation, reproduced and distributed with the permission of The MITRE Corporation. Known-exploited vulnerability data is public U.S. Government information; EPSS scores are provided by FIRST.

## Install

```bash
bench get-app https://github.com/<your-org>/alphax_grc_suite
bench --site <site> install-app alphax_grc_suite
# optional: bench get-app alphax_trust && bench --site <site> install-app alphax_trust
```

On Frappe Cloud: push to the linked branch; `after_migrate` seeds everything missing (idempotent, never overwrites edits).

**Moving a site from the separate apps:** GRC Suite (`alphax_grc`) and the Suite both define `GRC Control`, `GRC Policy`, `GRC Evidence` and other DocTypes with different fields, so they cannot share a site. Sites on `alphax_grc` move by export/import (see `docs/MIGRATION.md`). GRC Maturity is not part of the Suite (removed in 2.5); see `docs/MIGRATION.md`.

Your public product page is at **/grc**. Then open **/app/grc-process-map** (start here), **/app/grc-cockpit**, set up **GRC AI Provider** if you want the assistant, and build the audit universe at **/app/grc-auditable-entity/view/tree**.

## Tests

```bash
bench --site <test-site> execute alphax_grc_suite.tests.smoke.run      # Suite, 177 checks
bench --site <test-site> execute alphax_grc_suite.tests.ia_flow.run    # Internal audit lifecycle, 54 checks
bench --site <test-site> execute alphax_grc_suite.tests.v2121_flow.run # Automatic draft observations and IA dashboard, 35 checks
bench --site <test-site> execute alphax_grc_suite.tests.v213_flow.run  # AI automations, 61 checks
bench --site <test-site> execute alphax_grc_suite.tests.v214_flow.run  # AI protection, evaluations, Neotec AI link, 51 checks
bench --site <test-site> execute alphax_grc_suite.tests.v21_flow.run   # 2.1 additions, 30 checks
bench --site <test-site> execute alphax_grc_suite.tests.v28_flow.run   # 2.8 insights and KSA catalogues, 46 checks
bench --site <test-site> execute alphax_grc_suite.tests.v29_flow.run   # 2.9 regulatory change management, 72 checks
bench --site <test-site> execute alphax_grc_suite.tests.v210_flow.run  # 2.10 connectors, agents, board, ESG, consent, 90 checks
bench --site <test-site> execute alphax_grc_suite.tests.v211_flow.run  # 2.11 SAML, connector batch 2, data discovery, 35 checks
python3 -I verify_tree.py                                              # structural guard, run before every release
```

## Roles

| Role | Typical user | Access |
|---|---|---|
| GRC Manager | CISO / head of GRC | Everything, approves risk acceptances and policies |
| GRC Analyst | GRC team | Create and edit, no delete |
| GRC Viewer | Executives, auditors (read) | Read only |
| Risk Owner | Business owners | Own risks, treatment actions, KRIs |
| Control Owner | IT / process owners | Controls, evidence, test responses |
| Internal Auditor | Internal audit | Audit plans, engagements, findings, control tests |
| Data Protection Officer | DPO | RoPA, DSRs, incidents |
| GRC Board Secretary | Board or committee secretary | Meetings, agendas, board packs, minutes, opening and closing votes |
| GRC Board Member | Board and committee members | Sees only their own boards; casts their own votes |
| GRC Compliance Head | Head of compliance | Approves Not Applicable decisions and certifies closure of regulatory requirements; cannot certify their own |

| Trust Center Manager, Trust Responder | Sales / security | AlphaX Trust roles (see that app's README) |
| Chief Audit Executive | Head of internal audit | Approves ratings, plans, engagement launch, reports, QA statements and committee packs |
| Audit Manager | Audit managers | Reviews workpapers and reports, reopens signed-off work |
| Audit QA Reviewer | QAIP reviewer | QA reviews against GIAS |
| Audit Committee Member | Committee members | Read-only: universe, plan, reports, committee packs, oversight items |
| GRC External Auditor | External auditors (website user) | Audit portal only, for engagements granted through GRC Auditor Access |
| GRC Integration | API user for scanners | Evidence ingest endpoint |

All staff can see and acknowledge their own policy acknowledgements and training records, and nobody else's.

## Loading official standard text

The seeded catalogs contain structure, titles and Suite summaries, not licensed text. ISO wording is © ISO and the 108 ECC main controls should be loaded from NCA's official document. Use **GRC Framework → Actions → Import Requirements** with a CSV or XLSX file:

```
ref_id,title,parent_ref,level,is_group,description,guidance,evidence_hint,title_ar,theme
2-2-1,<control text>,2-2,Control,0,...
```

Control-to-requirement mappings can be bulk-loaded with `alphax_grc_suite.api.importer.import_mappings` (columns: `control_code, framework, ref_id, coverage`).

## AI evidence pre-review (optional)

Set **GRC Settings → Automation → AI Evidence Pre-Review**: an OpenAI-compatible base URL (Gemini, an on-prem Ollama/vLLM, or a Claude-compatible gateway), model and API key. Evidence is pre-reviewed when filed or when its file changes. Results are notes for the reviewer; the AI never accepts or rejects evidence. Leave it off to keep evidence inside the Kingdom.

## Agent / MCP tools

```
GET  /api/method/alphax_grc_suite.api.agent.manifest
POST /api/method/alphax_grc_suite.api.agent.call  {"tool": "list_risks", "arguments": {"rating": "High"}}
```

Read tools: `grc_summary`, `framework_readiness`, `search_requirements`, `search_controls`, `list_risks`, `get_risk`, `gap_summary`, `list_overdue`.
Write tools (two-step): `propose_risk_update`, `propose_finding`, `apply_proposal`. `run_check` runs a check now.
1.1 adds `simulate_remediation`, `verify_ledger`, `compliance_calendar`, `cvss_score` and `pre_review_evidence`. 1.3 adds `search_answer_library` and `ingest_status`.

## Evidence ingest

```
POST /api/method/alphax_grc_suite.api.ingest.findings
{"source": "aws-scanner", "source_version": "1.0.0", "run_id": "RUN-2026-11-29-01",
 "collected_at": "2026-11-29T05:00:00Z", "resource": {"type": "aws_iam_user", "id": "arn:..."},
 "evaluations": [{"control_framework": "SCF", "control_id": "IAC-06", "status": "fail",
                  "severity": "high", "message": "Console user without MFA"}]}
```

Send one document or `{"documents": [...]}`. Status is `pass / fail / not_applicable / inconclusive / skipped`. Unmapped references are reported back and logged; add a **GRC Ingest Mapping** to route them.

## Quality gates

```bash
python3 -I verify_tree.py                                              # structural guard
bench --site <scratch-site> execute alphax_grc_suite.tests.smoke.run   # 187 end-to-end checks, rolled back
bench --site <scratch-site> execute alphax_grc_suite.tests.smoke.run_permissions   # 19 role checks
```

Release 1.5.0 passed all three, together with the AlphaX Trust suites, on a fresh site and on 1.4 sites upgraded in place, on ERP version 16 (Python 3.14, MariaDB 10.11).
