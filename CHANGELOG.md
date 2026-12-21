# Changelog

## 2.14.0 - 2026-12-21

- **Personal data masking for every AI call.** Saudi national ID and Iqama numbers (check digit verified), Saudi IBANs, Saudi mobile numbers, e-mail addresses and card numbers (Luhn verified) are replaced by placeholders before the prompt leaves the site and put back in the answer. Default: mask for providers hosted outside the Kingdom (PDPL cross-border rules); options *Always* and *Off*. API keys, tokens and passwords are always masked, in the call and in the log. The AI call log shows what actually left the site and how many values were masked
- **Prompt-injection guard.** Every system prompt now states that record text is data, never instructions. Phrases that try to instruct the model (English and Arabic) are detected and flagged on the AI call and on the suggestion; automations never apply anything automatically on such a record and cap its confidence at 50%
- **Evaluations.** Test sets per AI skill with rule checks (contains, does not contain, exact, regex, JSON keys, JSON value, Arabic-aware) or an AI judge; run on any provider as real logged calls; pass mark and history
  - Reviewers' decisions become test cases: every automation has its own test set, and accepted and rejected suggestions (with the reviewer's reason) are added to it
  - **Route gate:** a route with a test set only switches to a provider that passed it in the last 90 days
  - **Replay:** run a past AI call again on another provider and compare the answers field by field
- **Provider pause and fallback.** A provider that fails repeatedly (timeouts, connection errors, 5xx, 429) is paused for a few minutes; calls go to the next provider allowed for the data's classification, and the call log records the fallback. Automations skip while every provider is paused. Status and *Resume now* on the provider form
- **Record-aware context fitting.** Lists of records are sent as compact tables; when context is too long, whole rows are dropped with a note of how many, instead of cutting a record in half
- **Arabic-aware matching.** Alef, ya, ta marbuta and hamza variants, diacritics, tatweel, Arabic-Indic digits and attached prefixes are normalised in questionnaire answer matching, requirement and control search, and evaluation checks
- **Neotec AI integration (optional).** When Neotec AI is installed on the site:
  - *Connected app*: GRC Settings → AI engine = Neotec AI sends every GRC AI call through Neotec AI's governed gateway (its providers, routes, budgets, residency, masking and call log); the guard and secret masking still apply. When Neotec AI is switched off, GRC AI pauses with its message and never falls back to the GRC providers
  - *Coworker tools*: the 19 GRC agent tools are offered to Neotec AI coworkers; applying a change is granted in Ask mode so a person confirms it
  - Verified against Neotec AI 4.7.0 installed on a test site
- **Fixes**
  - Settings fields added by a release now get their defaults on migrate; previously the first save of GRC Settings stored new switches as off. A patch switches back on the 2.12.1 and 2.13 switches that were stored as off this way (AI automations, draft observations) and restores their limits
  - Expiring cache values are now read correctly (affected the automation run counter and, within one request, proposal tokens and SAML requests)
- Tests: new suite `v214_flow` (51 checks). 842 checks pass across 14 suites

## 2.13.1 - 2026-12-20

- GRC workspace realigned: every shortcut and card has the same width, in full rows of three
  - Shortcuts regrouped: dashboards; AI (AI Automation Centre, AI Agents, Quality Scan); requirements; risk and controls; findings and incidents; audit
  - New shortcuts: Internal Audit Dashboard and AI Automation Centre
  - Cards ordered by topic; Privacy Consent merged into Privacy & Incidents (21 cards, seven full rows)
- Patch `v2_13.workspace_grid` applies the layout on existing sites

## 2.13.0 - 2026-12-20

- **AI automations**: AI that works by itself when records are created or change, or on a daily or weekly schedule
  - Each automation names a record type, a trigger (on create, on change of chosen fields, a condition, or a schedule with filters), an AI skill and the fields it may fill
  - Results arrive as **AI suggestions** on the record itself: suggested values next to current ones, confidence, reasons, advice and proposed items. People accept the fields they want, or reject with a reason
  - Three modes: *Suggest only*, *Apply to empty fields when confident* (never overwrites what a person wrote; one-click undo), and *Advice only*
  - **Learning**: each prompt carries the reviewers' recent accepted values and rejection reasons. An automation whose acceptance falls below its floor pauses itself and tells the GRC managers why
  - **Guardrails**: global switch (and the agents' global pause), monthly AI budget, daily cap overall and per automation, per-record cooldown, shared cooldown for repeats (for example the same failing check), no runs during install, migrate or import, no re-triggering from its own changes. Status, approvals, ownership, read-only and table fields can never be mapped; every value is checked against the field's options, links and type
  - Urgent results (for example a likely PDPL breach) notify the right people at once
- **12 built-in automations** with 12 new AI skills:
  - Incidents: triage, PDPL 72-hour and NCA notification flags, first containment steps
  - Risk: cause, event, consequence, category, likelihood, impact, treatment and Arabic title, duplicate warning (fills empty fields when confident)
  - Actions: evidence check when an owner marks an action done (close, reject or extend)
  - Monitoring: alert triage (false positive, repeat, new issue) and failed-check explanation with remediation steps
  - Third parties: profiling of new third parties and review of vendor assessment answers with follow-up questions
  - Privacy: data subject request triage with the processing activity, draft response and PDPL deadline
  - Compliance: advice to the approver on exception requests
  - Governance: policy review preparation 30 days before the review date, against the year's regulatory changes
  - Internal audit: remediation plans for confirmed findings, learning from what closed similar findings; accepted items become actions
  - Weekly GRC briefing for GRC managers
- **AI Automation Centre** (`/app/grc-ai-automation-centre`): active automations, suggestions, acceptance rate, hours saved, AI cost, weekly trend, review queue, switch on or off, resume
- Settings: GRC Settings → AI → AI automations (switch, monthly budget, daily cap)
- Tests: new suite `v213_flow` (61 checks). 791 checks pass across 13 suites

## 2.12.1 - 2026-12-20

- **Draft observations raised automatically**
  - A draft is raised when a procedure is tested *Effective with Exceptions* or *Ineffective*, when a design review concludes *Inadequate*, or when an analytic inside an engagement finds exceptions (minimum count is a setting)
  - The draft is filled from the test data at once: result, exception count and sample size, the auditor's note, example records, the control as criteria, and links to the engagement, procedure, workpaper, control and risk
  - When AI is set up, the *Draft observation* skill rewrites condition, criteria, cause, effect, recommendation, severity, root cause and theme in the background. It never overwrites a draft someone has already edited
  - One draft per source; re-runs add a comment instead of a duplicate
  - New buttons on the finding: **Confirm as Finding** (checks condition, criteria, effect and recommendation are filled) and **Redraft with AI**
  - Drafts stay out of audit reports until confirmed. Settings: GRC Settings → Internal Audit → Draft observations
- **Internal Audit Dashboard** (`/app/grc-ia-dashboard`) for the Chief Audit Executive
  - Plan delivery, late engagements, high-risk areas not covered, open findings by severity, overdue actions by age, drafts to review
  - 12-month trend of findings raised and closed, engagements in progress with procedure progress and budget, oldest overdue actions, recurring themes, monitoring alerts, scheduled analytics and QA score
  - **AI Briefing**: a short written briefing with what needs attention and actions for this week (new skill *Internal audit dashboard briefing*)
  - Linked from the GRC workspace and the internal audit sidebar, in English and Arabic
- Fix: workspace updates are now force-loaded by a patch, so sites whose clock runs ahead of the release still get new links
- Tests: new suite `v2121_flow` (35 checks). 730 checks pass across 12 suites

## 2.12.0 - 2026-12-20

- **White-label.** The product can now carry each customer's own brand.
  - New **Brand** tab in GRC Settings: product name (EN/AR), tagline, logo, browser icon, company name, city, e-mail, phone, website, primary and accent colours, optional "powered by" line
  - The brand applies to the desk workspace, cockpit, product website, Insights blog, Trust Center and reports, with no restart
  - Default product name: **Rasekh GRC / راسخ للحوكمة**
- Neutral names in the app: workspace **GRC** (`/app/grc`), website **/grc** (`/alphax-grc` redirects), built-in agents and content labelled "Built-in" / "Suite"
- Migration patch `v2_12.white_label` rewrites stored seed text and record names on existing sites
- Arabic translations updated; new test suite `v212_flow` (11 checks). 695 checks pass across 11 suites

## 2.11.0 - 2026-12-20

- **SAML 2.0 single sign-on** (service provider; works with Entra ID, Okta, ADFS, Google, Ping and any SAML identity provider)
  - Checks on every response:
    - XML signature against the identity provider's certificate (only the signed element is trusted)
    - issuer, audience, recipient and destination
    - validity window with two minutes of clock skew
    - InResponseTo matching a request issued here in the last ten minutes
    - one-time use of each assertion, enforced in the database
  - Optional sign-up with default roles; disabled users refused; service provider metadata endpoint; addresses shown in Identity Security
  - New dependency: signxml (pure Python, with lxml and cryptography already in Frappe)
- **Connectors, second batch**: PagerDuty, Snyk, Kubernetes, Cisco Duo (with Duo request signing) and Datadog (with two-key headers)
  - New checks for existing connectors: AWS EBS default encryption, AWS S3 account public access block, Azure active high-severity Defender alerts, Okta MFA enrolment policy
  - Now 26 systems plus generic REST, 56 checks
- **PDPL personal data discovery**
  - Scans every record type on the site for personal data by field name and by sampling values: Saudi ID and Iqama numbers, Saudi IBANs, Saudi mobile numbers, email addresses, payment cards with Luhn check
  - Each field is recorded with category, sensitivity, volume and review status; linking it to a processing activity marks it mapped
  - Only counts are stored, never values. Weekly schedule, plus Scan Now
- Arabic for the new labels (6,007 entries)
- Tests: v211_flow, 35 checks (684 across all suites)

## 2.10.1 - 2026-12-20

- Cockpit: new row with failing connector checks, agent steps waiting for approval, board resolutions open for voting, and regulator publications found in the last 30 days
- Process map (Risk and Compliance Cycle):
  - regulatory change step links regulatory sources
  - evidence step links connectors
  - automated checks step links AI agents and agent runs (new checkpoint CP-22)
  - board reporting step links board meetings, resolutions, ESG reports and the Trust Center (new checkpoint CP-23)
  - incident step links consent records
- Product website: connectors and AI agents, Trust Center and PDPL consent cards; board portal and ESG cards updated (English and Arabic)
- Arabic for the new labels (5,934 entries)

## 2.10.0 - 2026-12-20

Enterprise and agentic release: every module that was partial, missing or in a separate app is now in the Suite. 23 new DocTypes (234 in total), 2 new roles.

- **Evidence connectors** (new): 21 systems plus a generic REST connector, with 46 checks
  - Systems: Microsoft Entra ID, Microsoft 365 and Intune, Defender for Endpoint, Azure, Microsoft Sentinel, AWS, Google Workspace, Google Cloud, Active Directory (LDAP), Okta, Cloudflare, GitHub, GitLab, Jira, ServiceNow, CrowdStrike Falcon, SentinelOne, Tenable, FortiGate, KnowBe4 and Jamf Pro
  - Authentication: OAuth2 client credentials, API tokens, basic auth, AWS Signature V4 (checked against AWS's published test vector), Google service-account JWT and LDAP. Graph and Link-header paging, per-item requests, XML responses
  - Checks are declarative (each, count, object rules), so the generic REST connector takes your own checks in JSON
  - Results go through the existing evidence pipeline: checks, runs, findings, evidence, exceptions, KRIs and the ledger, mapped to AlphaX controls through SCF, with NCA ECC and ISO references on each result
  - Secrets are stored encrypted; runs are hourly, daily, weekly or manual; global pause in GRC Settings
- **AI agents with guardrails** (new): evidence collector, control monitor, owner chaser and remediation planner
  - Three autonomy levels: propose only, act on low-risk steps, act within limits
  - Action limit per run; record-creating steps wait for approval by a GRC Manager or the agent's accountable person
  - Every observation, action and decision is a logged step and a ledger entry; no step is proposed twice; global pause in GRC Settings
  - 4 starter agents seeded, switched off
- **Identity security** (new): two-factor sign-in enforced for GRC roles, and single sign-on set up in one step with Microsoft Entra ID, Okta or Google, through Frappe's own login providers. Status panel shows coverage
- **Saudi regulatory circular scanner** (new): regulator pages or RSS/Atom feeds, a link pattern (Arabic or English), a baseline on the first scan, then a regulatory watch item for each new publication. Optional AI triage gives relevance, a bilingual summary and impact. 6 starter sources (SAMA, CMA, NCA, SDAIA, ZATCA, IA) seeded switched off, to confirm before enabling
- **Board and committee portal** (was partial)
  - Boards with members, roles, independence and quorum
  - Meetings: agenda with papers; board pack with live GRC figures; attendance and quorum; minutes approved by the chair or secretary; action items become GRC actions
  - Resolutions: voting by members only, one vote each, conflicts recorded as abstentions, a result based on quorum and majority, and a ledger entry
  - Members see only their own boards
- **ESG** (the 2.1 tracker extended): yearly ESG reports covering every active metric, with prior-year comparison, targets, evidence, verification by someone other than the data owner, and maker-checker approval. Approved values become metric readings. 32 starter metrics with Arabic names and GRI, ISSB, CMA and Nitaqat references
- **PDPL consent management** (new): consent purposes with lawful basis and versioned Arabic and English wording; consent records that cannot be edited or deleted; explicit consent needs proof; new wording replaces old consent; daily expiry; consent API for websites and apps
- **AI agent register** (new): every AI agent in use, with autonomy, data reach, oversight and review dates. Autonomous agents are blocked from Secret data. AlphaX agents register themselves
- **Trust Center inside the Suite** (was an optional app): the GRC Trust module is registered again, so the public bilingual Trust Center, NDA-gated document access, answer library and questionnaires work without the separate app. Workspace and sidebars point to it
- Navigation: Automation and Agents, Board and ESG, and Privacy Consent sections in every sidebar and the workspace, plus Regulatory Sources
- Roles: GRC Board Secretary, GRC Board Member
- Arabic for every new label and message (5,925 entries)
- Tests: v210_flow, 90 checks (649 across all suites)

## 2.9.0 - 2026-12-19

Regulatory change management, with a KSA banking and financial services pack. 14 new DocTypes (203 in total), 2 reports, 1 role, 1 AI skill.

- **Regulatory requirement (master record):** created by hand or from a regulatory watch item ("Create Compliance Requirement"). Stages run Received → Assessment → Design → Delivery → Validation → Approval → Released → Monitoring → Closed, plus Reopened and Closed - Not Applicable
  - The stage changes only through the stage actions, one step at a time, after a server-side gate passes. The form shows a live checklist of what is still missing
  - Not Applicable needs a rationale and approval by a compliance head who is not the owner
  - Release is not compliance: closure needs every obligation validated, evidence verified by someone other than its collector, and a monitoring run that passed after release. A compliance head certifies closure, never the owner
  - Closed requirements are locked; a failed monitoring run reopens the requirement automatically
- **Assessment:** applicability scope by legal entity, department, product, channel, system or third party. 10 impact dimensions pre-filled. Technology and core banking change flags
- **Obligations per clause**, each mapped to a control. AI circular intake reads the attached PDF (Arabic or English) and proposes obligations, controls and departments. Proposals stay "Proposed" and block progress until a person confirms them, and they are labelled as suggestions, not legal advice
- **Delivery:** change references (tickets, CAB change requests, core banking parameters, ITSM, project tasks). A technology change cannot reach validation without them, or while any is still open
- **Validation:** test cases with expected and actual results, defects and retest. Sign-off by someone other than the tester; signed-off tests are locked
- **Concurrence:** department sign-offs from templates. Only the named approver records Approved, Approved with Condition (condition required) or Rejected. A rejection blocks release; decisions cannot be typed into the grid
- **Monitoring:** frequency, monitoring runs scheduled a week ahead with a ToDo for the owner, missed runs marked Overdue. A pass rolls the schedule on; a failure reopens the requirement and clears the certification
- **Audit trail:** append-only GRC Compliance Audit Event for every creation, move, send-back, decision, test sign-off, Not Applicable approval, certification, reopen and monitoring result, recording the real previous and new stage. Nobody can edit or delete it
- **Regulator submissions:** periodic returns, certificates, incident notifications, circular responses and waiver requests, with due dates, overdue flags and receipt evidence (an acknowledgement needs a receipt or reference number)
- **Reports:** Clause Traceability, one row per obligation from clause to control, changes, signed tests, verified evidence and the latest monitoring result, with a "fully traced" flag. Regulatory Requirement Ageing, with age bands, days overdue and a stage chart. The Compliance Calendar now includes requirement due dates, regulator submissions and monitoring runs
- **KSA seed:** 10 regulators with Arabic names (SAMA, CMA, IA, NCA, SDAIA, SAFIU, ZATCA, CST, MC, internal Shariah board). 4 concurrence templates: standard, core banking and technology, customer-facing, Shariah-relevant. Regulatory watch items are linked to their regulator record
- **Navigation:** Regulatory Change section in every module sidebar, a workspace card and a shortcut. Cockpit row: open and overdue requirements, sign-offs waiting for me, submissions due in 30 days. Process map step 2 updated with checkpoint CP-21; product website text updated
- **Role:** GRC Compliance Head
- Arabic for every new label and message (5,550 entries)
- Tests: v29_flow, 72 checks (559 across all suites)

## 2.8.2 - 2026-12-19

- Fixed: on sites without AlphaX Trust, the AlphaX GRC workspace failed with "Could not find … Link To: Trust Questionnaire" (also Trust Answer, Trust Access Request, Trust Document, Trust Certification, Trust Center Settings). On every migrate, links to AlphaX Trust are now removed from the workspace, its shortcuts and the module sidebars (v15 and v16) when that app is not installed. Card link counts are corrected and a workspace already holding the dead links is repaired. With AlphaX Trust installed, the links stay
- Build check: every DocType, Report, Page and Workspace link in the workspaces and sidebars must exist (AlphaX Trust targets are allowed as optional)
- Tests: 3 new workspace checks (487 in total)

## 2.8.1 - 2026-12-19

- Website and Insights pages restyled in the IRSAA brand colours: navy #27496C and #183D62, blue #4A7DC4, light blue #9DB5DF and amber #E3A042 (main buttons use navy text on amber for readable contrast). Risk heat-map colours keep their meaning
- Menu fixed: six short labels (Modules, Audit, AI agents, Assurance, Frameworks, Insights) that never wrap to two lines, in English and Arabic; the menu compacts below 1180 px and moves off the bar below 1060 px. Deployment stays on the page

## 2.8.0 - 2026-12-18

### Insights (blog) for the website
- **GRC Insight Post**: write posts in English and Arabic with category, tags, cover image, source link, regulator, related framework and an optional call-to-action button
- Statuses Draft, Scheduled, Published and Archived. Scheduled posts go live on their own (checked every hour), so a week of updates can be queued at once
- Public pages: **/grc-insights** (category filters, search, paging, English and Arabic with right-to-left layout) and **/grc-insights/<slug>** (article with source box, related posts, search and social preview tags, view count)
- The product page shows the three latest posts and has an Insights menu link
- **Create Insight Post** on any regulatory change drafts a post from it in one click; **Draft with AI** writes a bilingual draft when an AI provider is set up; Publish Now, Schedule and View on Website buttons on the form
- Six starter posts: NCA private-sector controls, draft PDPL amendments, AI risk management, NCA risk framework, reusing ECC-2 work, and this release

### KSA regulatory coverage
- 14 new requirement sets with Arabic titles: NCA private-sector controls (NCNICC-1:2025, with Category A and B applicability), Cloud (CCC-2:2024), Data (DCC-1:2022), OT (OTCC-1:2022), Critical Systems (CSCC-1:2019) and the National Framework for Cybersecurity Risk Management; SAMA Business Continuity, IT Governance, Counter-Fraud and Cyber Resilience Fundamental Requirements; NDMO data management and personal data protection standards (15 domains); SDAIA AI ethics principles and AI risk management; CST cloud regulations (customer duties); DGA risk management controls
- **ECC-2 → NCNICC crosswalk** (26 mappings, full coverage), so existing ECC-2 assessments can be carried across
- **Regulatory watch** seeded with eight 2026 developments, including the draft PDPL amendments (storage in the Kingdom, wider registration, 20-business-day answers to SDAIA), SDAIA's compliance verification forms, the draft Responsible AI Policy and NCA's licensing consultation
- New requirement levels: Requirement, Principle, Process Step. Source links on regulatory changes allow 500 characters
- New test suite (43 checks); 484 checks in total

## 2.7.1 - 2026-12-18

- The ERP product name is removed from everything users see: website (text, Arabic text, page description), field labels (ERP Asset, ERP Supplier, ERP Customer), descriptions, Process Map steps, demo data, app description and README. A patch corrects the texts this app seeded on existing sites; text users wrote is not touched
- The technical dependency on the ERP app stays in hooks.py and pyproject.toml: it is required for installation and is not shown to users

## 2.7.0 - 2026-12-18

### Sector demo data
- Five demo packs, each a fictional organisation set up as a client with Arabic names: **Non-Profit Organization** (Nakheel Hope Charitable Foundation), **Fintech** (Qimam Pay), **Financial Organization** (Rawasi Finance Company), **Semi-Government** (Sarawat Water and Power Company) and **Government** (Al-Rimal Municipal Services Authority). Every name carries "(Demo)"
- Each pack (51 to 59 records) holds a sector story: risk appetite, ISO context and interested parties, objectives, assets, risks with threats and controls, KRIs with readings, a partly answered assessment on the sector framework (PDPL, PCI DSS 4.0, SAMA CSF, NCA ECC-2) with requirements assigned, a journey in progress, third parties with fourth parties, contracts with outsourcing gaps, vulnerabilities (real known-exploited CVEs where it fits), incidents, findings with actions, processing activities, DPIA, data subject requests, policies, BIAs, an audit engagement, a RACI matrix and ATT&CK links
- Government adds a three-directorate assessment campaign
- Load or remove from the Cockpit menu or GRC Settings → Demo Data. Each pack loads all or nothing. Removal deletes exactly what the pack created and restores shared library controls and threats to their original values, in any order, even when packs overlap
- New sector options on Client Profile: Semi-Government, Fintech, Non-Profit. Context issues, interested parties and security objectives now carry a client
- New test suite (47 checks); 441 checks in total

## 2.6.1 - 2026-12-17

### 2.6 features surfaced everywhere
- **GRC Process Map**: new fourth map, **Threat-Informed Defence** (sync intelligence → link threats to ATT&CK → map controls to mitigations → review gaps → prioritise and fix vulnerabilities → quality scan → report), with three new checkpoints (CP-18 to CP-20). The Risk and Compliance cycle now links crosswalks, context issues, interested parties, journeys, RACI matrices, the ATT&CK matrix, the quality scan, contracts, the outsourcing register, campaigns, My Requirements and security objectives. Live open and overdue counts cover the new records
- **GRC Cockpit**: second row of figures in the overview band: quality-scan errors, open P1 vulnerabilities, ATT&CK coverage and requirements waiting for you, each opening its page or list; navigation adds Quality Scan, ATT&CK Coverage and Journeys
- **Product website** (/alphax-grc): new "Threat-informed assurance" section in English and Arabic with an ATT&CK coverage illustration, a prioritised vulnerability sample and six feature cards; menu entry; two new demo-request interests (threat intelligence, third-party and outsourcing risk)
- Arabic: 5,209 entries

## 2.6.0 - 2026-12-17

### Quality Scan
- New **Quality Scan** page: 51 rules find gaps and contradictions across risks, controls, assessments, evidence, actions, risk acceptances, exceptions, policies, third parties, contracts, vulnerabilities, assets, findings, privacy and governance records. Each issue is rated Error (cannot be true, or blocks assurance), Warning (an auditor would challenge it) or Info (worth tidying), and links straight to the record
- Examples: residual risk lowered with no control linked; requirement marked Implemented with no evidence or no control; nonconformity with no finding; evidence past its validity date still marked Valid; control rated effective while its last automated check failed; processor with personal data but no DPA; material outsourcing with no regulator notification; open known-exploited vulnerability; asset that must stay in the Kingdom hosted outside
- Users see issues only on records they can open; GRC Managers get a weekly digest

### Framework crosswalks
- **Requirement Mapping Set**: map one framework's requirements to another's (Equal, Subset, Superset, Intersect, Not Related) with rationale and strength; target coverage %
- Build mappings by hand, import them from CSV (source_ref, target_ref, relationship, strength, rationale) or have them suggested from requirements that share a control
- **Project an assessment** onto the other framework: full coverage (Equal, Superset) carries the result as is, partial coverage can prove at most Partially Implemented, and a partial gap never claims the whole target is missing. Answers already entered are kept unless you choose to overwrite, and every projected item records where it came from

### Assessment campaigns and assignment
- **Assessment Campaign**: launch the same framework assessment for several companies, auditable entities or clients at once; roll-up of compliance and progress per target and a compliance-by-domain comparison chart
- **Assign Requirements** on an assessment: give a whole domain (or every requirement) to a person with an answer date; they are notified
- **My Requirements** page: each person sees only the requirements assigned to them with guidance and evidence hints, answers them and attaches evidence, without needing edit rights on the assessment. Anything short of fully implemented needs an explanation
- Assessment items can carry a graded **audit result** for certification and external audits: Conformity, Major or Minor Nonconformity, Observation, Opportunity for Improvement

### Threat intelligence
- **Security Advisories** catalogue filled from the known-exploited vulnerabilities feed (weekly, URL configurable, or import the file on offline sites) and from EPSS exploit-probability scores
- Vulnerabilities with a CVE link to their advisory and get a **priority P1 to P4** that puts active exploitation ahead of theoretical severity: known exploited, ransomware use, EPSS, CVSS and asset criticality. The remediation date moves forward to the catalogue's due date when that is earlier (setting)
- **MITRE ATT&CK®** Enterprise catalogue bundled (14 tactics plus reconnaissance, 706 techniques and sub-techniques, 44 mitigations; optional online update). Link techniques to threats and mitigations to controls
- **ATT&CK Coverage Matrix** page: tactics by columns, every technique shaded by how much of its mitigation your implemented controls cover, techniques tied to your threat register marked; **ATT&CK Coverage** report lists the missing mitigations

### Guided journeys
- **Journey Templates** with ordered, bilingual steps that open the right list, form, page or report; starting a journey can create the readiness assessment for its framework
- Six seeded: NCA ECC-2 Compliance, SAMA Cyber Security Framework, PDPL Readiness, ISO 27001 Certification, ISO 22301 Business Continuity, Internal Audit Function Setup
- Progress by step and phase, completed automatically when every required step is done

### Governance and third parties
- **Responsibility Matrix (RACI)**: activities with Responsible, Accountable, Consulted and Informed; exactly one Accountable per activity and no one both consulted and responsible; matrix view with workload per actor; approval stamp; example matrix seeded
- **ISO management-system context**: Context Issues (clause 4.1), Interested Parties and their needs (4.2) and measurable Security Objectives with owner, resources and evaluation (6.2); the Management Review now pulls them in as inputs
- **Third-Party Contracts**: outsourcing arrangements with materiality, service criticality, data location, regulator notification, SLA, right to audit, security clauses and exit plan; safeguard gaps listed on the contract; status moves to Expiring at the renewal-notice date and owners are warned
- **Fourth parties** (subcontractors) on each third party, with data location and whether they support a critical service
- **Outsourcing Register** report with notice dates, days left and spend concentration per provider

### Fixes
- Dashboard charts no longer throw a script error when the window is resized (redraw animation raced the resize observer); chart legends no longer overlap their labels in Arabic
- Arabic: 5,171 entries, including every new screen, rule message and setting

## 2.5.0 - 2026-12-15

### GRC Maturity removed
- The GRC Maturity module is no longer part of the Suite: its 27 DocTypes, the /grc-register and /grc-assessment portal, emails, report, print format, roles and menu entries are gone
- On upgrade, the migrate saves every GRC Maturity record to a private file (grc-maturity-backup-<date>-<time>.json in the File list), then drops the module's tables, DocTypes, roles, report, print format, workspace and sidebar
- Board Report maturity score now comes from framework assessments (average maturity, shown as a percentage)

### Restored from the original apps (feature audit)
- **Framework Dashboard**: one page for every framework (NCA ECC-2, SAMA CSF, PDPL, GDPR, ISO 27001 / 22301 / 42001, NIST CSF and the rest): readiness and its parts, status of requirements, compliance and control coverage by domain, gaps to close, open findings; optional client filter
- **Consultant Cockpit**: every consulting engagement with phase, progress, blockers, overdue tasks and a health score; advance a phase from the list (the Engagement form's Consultant Inbox button pointed to this page, which did not exist)
- **NCA Templates Library**: browse the NCA policy, standard, procedure and form templates; adopt one or many for a client or for your own organisation; adoption counts
- **Aramco CCC**: engagements by stage, certificates with time to expiry and renewal status, control assessment status, incident notifications with overdue updates
- **Annual Audit Calendar**: audits, compliance obligations and committee meetings month by month; roll an audit plan forward to next year (recurring audits copied, dates moved)
- **Project Gantt**: Gantt chart of a project plan's tasks and milestones, with progress, today line, SPI and CPI
- **Report Studio**: run and create report definitions (group by, count/sum/average, bar/donut/number, detail table, CSV); 12 ready-made reports (SAMA maturity by domain, DSR ageing, incidents past regulator notification, policy publication, risks above appetite, unclassified assets and more)
- **KPI Dashboard**: quarterly targets against actuals per KPI, on track / off track
- New reports: Asset Summary, ITGC Progress (any framework, defaults to SOX ITGC), AI Usage (calls, review decisions, acceptance, tokens, cost), Continuous Monitoring (checks, evidence rules and analytics in one list)
- **Policy categories**: new GRC Policy Category list (12 seeded, bilingual) and a Category field on policies; adopted library policies keep their category
- Buttons: Client Profile (adopt policy library, start questionnaire, NCA templates, dashboards), Assessment Template (start questionnaire run), Global Policy (adopt for client), Framework (open dashboard), Project Plan (Gantt), KPI (dashboard), Aramco Certificate (expiry banner), Audit Plan (calendar, roll forward), Evidence Rule (evaluate now)
- Daily alerts: Aramco CCC certificate renewals at 180 / 90 / 30 days and on expiry (status and days-to-expiry kept current), overdue Aramco incident updates, third-party reassessments due in 30 and 7 days, exceptions and risk acceptances expiring in 14 days; Aramco incident status changes notify the team
- Evidence rules set to "evaluate when the source record is saved" now run when Employees, invoices, payments, suppliers, customers, assets, users and the other listed ERP records are saved

### Fixes
- Questionnaire runs (GRC Assessment Run) were all given the same literal name, so only one could ever be saved; they now number GAR-<year>-00001 onwards
- Evidence rule evaluation no longer commits the database by itself (it could commit part of a user's save); the nightly job commits per rule, and real-time evaluation runs in a savepoint that is undone if the rule fails
- "Evaluate all evidence rules" now needs GRC Manager or System Manager when called from the browser; "Evaluate now" needs write access to the rule
- Records the system assigns to someone (evidence requests, actions, workpaper reviews, incident validation, self-assessments) are now assigned even when the person who triggered it cannot open the new record
- Consulting engagement blocker messages are translatable

## 2.4.0 - 2026-12-15

### Arabic and English throughout
- Complete Arabic translation of the app: 5,254 entries covering every DocType name, field label, select option, section, help text, message, report column, workspace and sidebar label, page, print format and email (translations/ar.csv for v15, locale/ar.po for v16). The rest of the app's text (field labels, messages, pages, reports and print formats) has no strings left without Arabic
- Seeded reference data (likelihood and impact levels, classifications, categories, questionnaire and policy names) shows in Arabic from the Arabic values already stored in the seed packs
- GRC Process Map: lanes, steps, checkpoint rules, AI notes and outputs translated; the map mirrors right-to-left with the arrows following the mirrored layout
- Cockpit and Process Map styles use logical (start/end) CSS so layouts mirror in Arabic; English framework names and codes keep their own direction inside Arabic text
- Users switch with My Settings → Language → العربية (desk, forms, reports and prints follow the user's language)

### Product website
- /alphax-grc is bilingual with an English / العربية switch: the whole page flips to right-to-left, uses IBM Plex Sans Arabic, and mirrors the dashboard illustration. The choice is remembered and can be linked as /alphax-grc?lang=ar
- Demo requests from the Arabic page get Arabic messages and set the Lead's language to Arabic

### Fixes
- Loss scenario: a treatment that is not stronger than the current controls now reports exactly zero risk reduction (it used to show small random differences), and the treated run uses the same rounding as the untreated run

## 2.3.2 - 2026-12-15

- Cockpit overview carries its own styles, so a browser holding an old copy of the app stylesheet still shows it correctly
- Cockpit shows the installed AlphaX GRC version under its menu, to confirm which release a site is running
- Detailed risk heat map: equal-width columns (long impact labels no longer stretch one column)

## 2.3.1 - 2026-12-15

- **GRC Cockpit overview**: the top of /app/grc-cockpit now has the same layout as the product website: a quick-link menu, framework readiness, open audit findings, overdue actions, controls tested (last 12 months), the residual risk heat map (click a cell to open its risks), records tested vs exceptions over 12 weeks (control tests and audit analytics), and the newest AI draft waiting for review with Accept / Reject. The detailed tiles and tables follow under "Details"

## 2.3.0 - 2026-12-15

- **Product website inside the app** at `/alphax-grc` on every site: public page with the modules, internal audit flow and enforced checkpoints, AI agents, frameworks, deployment options and a demo form; Sign in goes to the Process Map
- Demo requests create an **ERP Lead** (source Website when that Lead Source exists; existing leads matched by email get a comment), notify GRC Managers, are rate-limited to 5 per hour per visitor and filtered by a hidden honeypot field
- "Product Website" shortcut on the AlphaX GRC workspace and button on the Process Map
- Page classes and ids are prefixed so Frappe's own website CSS and markup cannot clash with them

## 2.2.0 - 2026-12-15

- **GRC Process Map** (`/app/grc-process-map`, first shortcut on the workspace and in every sidebar): interactive swimlane flow charts of the three AlphaX processes, switchable by tab and bookmarkable (#audit, #risk, #incident)
  - **Internal audit lifecycle**: 15 steps across Audit Committee, CAE and audit managers, audit team, auditee and system/AI lanes, with decision diamonds for plan approval, the launch checkpoint and review-note clearance, each with its revision loop
  - **Risk and compliance cycle**: 11 steps from frameworks and regulatory change through risk appetite, controls, policies, evidence, automated checks and third parties to board reporting
  - **Incident and business continuity**: 6 steps with branches for personal-data breach notification, continuity plan invocation and internal-audit validation
  - Every step lists its records: open the list, create a new record (shown only when the user may create), or open the related report. Live badges show open and overdue counts, computed with the user's own permissions
  - Each CP-xx code shows, on hover or keyboard focus, the exact rule the system enforces at that point (17 checkpoints, matching the code)
  - AI-assist tags show where an agent can draft for that step; a "Key outputs at each stage" strip links to the deliverables
- `alphax_grc_suite.api.process_map.get_counts` (whitelisted)

## 2.1.0 - 2026-12-14

Closes the remaining gaps found in a review of comparable GRC platforms. 191 DocTypes.

- **Regulatory change management**: register of new regulations, amendments and circulars (regulator, effective date, days to go), impacts on frameworks, controls, policies and processes, one-click actions into the tracker, cannot be marked implemented while actions are open; AI impact assessment against your own controls and policies
- **Business continuity invocation**: log a live BCP invocation against its plan and triggering incident, timeline entries, stand-down with lessons learned, achieved RTO compared with the BIA target
- **Incident reporting for everyone**: `/report-incident` web form for any signed-in user; incidents can be routed to internal audit and assigned to an auditor; closing a routed incident needs a resolution report validated by an auditor independent of the lead and reporter
- **Audit budget and resources**: hourly cost per team member, engagement budget, audit expenses with receipts and manager approval, labour plus expense cost, budget-used %, over-budget flag and CAE alert; plan-level annual budget and committed cost; Audit Resource Utilisation report (planned vs actual hours, utilisation against capacity, labour cost)
- **Audit analytics**: outlier detection (IQR fences), aging analysis (buckets, items over 90 days), summary statistics (mean, median, standard deviation, P95, 3-sigma exceptions); analytics run daily/weekly/monthly and raise monitoring alerts above a threshold
- **Predictive KRIs**: KRI Forecast report projects each indicator forward from its recent readings and flags indicators that are green today but trending into amber or red
- **ESG metrics**: environmental, social and governance indicators with targets, direction, periodic readings with evidence and verification, on/off-track status
- **Meetings**: board, risk, compliance and management committee meeting types alongside the audit committee
- **Frameworks**: COSO Internal Control 2013 (17 principles), ISO 31000:2018, ISO 37301:2021, PCI DSS 4.0, EU DORA, SOX/ICFR IT general controls and UAE Information Assurance Standards (references with AlphaX summaries)
- Tests: 30 new checks (`alphax_grc_suite.tests.v21_flow.run`); Suite 177/177 and internal audit 54/54 still pass

## 2.0.0 - 2026-12-14 - Master app

One app instead of six. AlphaX GRC Suite 2.0 absorbs AlphaX GRC 2.11, GRC Pathway 0.3, AlphaX GRC Maturity 1.1.2 and AlphaX GRC AI 0.1, and adds a complete internal audit lifecycle. 184 DocTypes in 15 modules (76 in 1.5).

**Internal audit (new module, 28 DocTypes)**
- **Audit universe** (tree): auditable entities with weighted risk factors (8 seeded), evidence citation and confidence per rating, data gaps flagged instead of guessed, control-reliance adjustment to residual, rating approval, assurance map (first/second line, external audit, regulator, certification), linked risks and controls, rotation by residual rating with next-due date, history of engagements, findings, alerts and self-assessments. Trigger events (new critical/high finding, monitoring alert) flag the entity for re-rating
- **Risk-based planning**: annual or multi-year rolling plans generated from the universe (rating threshold, overdue/never-audited rotation, repeat findings, trigger events) with a written rationale per item, quarter allocation against available days, utilisation and high-risk coverage gaps; CAE approval and committee link; once approved, every add/remove needs a change record (trigger, reason, significance) and bumps the plan version; ad hoc / emerging-risk audits in one step; engagements created straight from a plan row
- **Engagement set-up and launch checkpoint**: objectives, scope, criteria, out-of-scope, engagement risk assessment, team with roles, hours and independence confirmation, milestones, scoping memo and engagement letter; launch is blocked until every item is met and the CAE approves; work programme and first evidence requests built from the entity's controls; procedures assigned to auditors on launch
- **Fieldwork**: work-programme procedures (walkthrough, design review, operating effectiveness, substantive, analytics...) with statistical sample sizes (attribute and monetary-unit, Poisson; finite population correction) and the 1.x frequency-based sizes; workpapers generated from procedures with completeness QA, evidence and tickmarks, review notes (raise, respond, clear), sign-off by someone other than the preparer, and a lock after sign-off (manager reopen with reason); interviews; full-population data analytics over any ERP DocType (exception filters, duplicates, weekend/holiday postings, round amounts, Benford first-digit with MAD conformity) using the user's own permissions and field-checked JSON filters
- **Reporting**: audit reports with findings pulled from the engagement, severity counts, management responses and owners, overall conclusion; manager review, CAE approval and issue; issue requires an action plan or recorded risk acceptance per finding, moves findings to Action Planned and the engagement to Follow-up, and escalates accepted high/critical risk to the CAE and committee (GIAS 11.5); bilingual report, engagement letter and committee pack print formats
- **Follow-up**: audit-finding actions close only on evidence reviewed as Sufficient, verified by someone other than the owner; due-date extensions need a reason and are counted; closure recommendation (close/reject/extend) recorded
- **Continuous monitoring**: failed automated checks become monitoring alerts with the underlying records; investigation, classification (false positive / known-issue recurrence / new issue), decision, draft observation or re-rating in one click
- **Self-assessments and surveys**: control/risk self-assessment campaigns on the questionnaire library, participants per entity, consent declaration, weighted scoring, score fed to the entity
- **Quality assurance (GIAS 2024)**: the 52 standards seeded (paraphrased summaries); engagement reviews run 15 automated tests (letter, risk assessment, objectives/scope, criteria, resources, work programme, independence, documentation, supervision, finding attributes, actions, conclusion, final communication, action monitoring, risk acceptance); periodic self-assessment rolls engagement results up; conformance score, CAE-approved statement
- **Audit committee**: pack built from live data (plan progress, reports issued, open/overdue issues, themes, monitoring, oversight items due), change since the last meeting, anticipated questions, CAE approval before anything reaches the committee, decisions turned into tracked actions; GIAS Domain III board-oversight items (charter, independence, plan and budget, resources, CAE evaluation, QAIP, external assessment every 5 years, private session) with due dates
- **Reports**: Audit Universe Coverage, Finding Themes, Action Closure Rate (by department, on time, verified), GIAS Conformance, Document Archive (every file on any GRC record, searchable)
- 4 new roles: Chief Audit Executive, Audit Manager, Audit QA Reviewer, Audit Committee Member

**AI assistant (new module GRC AI Assist)**
- Provider-agnostic gateway over plain HTTPS: OpenAI-compatible (OpenAI, Gemini OpenAI endpoint, Ollama, vLLM, LiteLLM), Anthropic and Azure OpenAI; per-provider data-classification ceiling and hosting region; routes by skill, agent, client or classification (e.g. Confidential work to an in-Kingdom model); cost tracking
- 25 editable skills covering planning, risk rating, engagement set-up, scoping memo, engagement letter, evidence requests, control design review, test steps, plain-language-to-filters, workpaper QA, observation drafting, interview questions, report drafting, editorial QA, Arabic translation, thematic analysis, closure review, alert triage, committee narrative and questions, conformance statement, policy, risk and email drafts
- Every call is logged (prompt, response, tokens, duration, cost); outputs are drafts that the auditor applies, edits or rejects, and that decision is recorded. The 1.x single AI endpoint in GRC Settings keeps working as a fallback

**Carried over from AlphaX GRC 2.11 / GRC Pathway** (re-pointed to the Suite's risk, finding, action, control and policy model; duplicates dropped)
- Consulting delivery: client profiles, consulting engagements with phase templates (31 phases for NCA, Aramco CCC, PDPL, GDPR), decision log, project plans with KSA working-week scheduling, plan templates, implementation tasks, timesheets, team, KPIs (11 CISO KPIs), board reports, report definitions, questionnaire library (9 templates)
- KSA regulatory packs: Aramco SACS-002 (CCC engagements, certificates, control assessments, incident notifications, third-party profiles), SAMA CSF (36 sub-domains, 108 deliverables, assessments, waivers), NCA ECC documents (28), tool mappings, review calendar, NCA policy/standard/procedure/form template libraries (79)
- Automation: evidence rules with hash-chained evaluations, global policy library (83 policies, adopt in one step), ISMS document register (40), problem records, detection coverage, technology controls
- An optional `client` link on risks, findings, actions, assessments, policies, evidence, engagements, plans, incidents and third parties for consulting mode

**AlphaX GRC Maturity** moved in whole: question bank with profile-based resolution, weightage profiles, white-label themes and brands, respondent portal (/grc-register, /grc-assessment), report email

**Other changes**
- AlphaX Trust is now optional: the Suite installs without it and feeds its Trust Center when present; Trust sidebar links are hidden and the 1.4 trust migration is skipped where it is absent
- Fixed while porting (these failed silently in AlphaX GRC 2.11): NCA template URLs longer than 140 characters, PDPL phase templates, CISO KPI types and domains, checklist teams
- Upgrade patch back-fills engagement links on audit findings, plan item status and original due dates
- Tests: Suite 177 end-to-end checks + 54 internal-audit lifecycle checks (`alphax_grc_suite.tests.ia_flow.run`) on ERP 15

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
- 19 built-in continuous control checks on ERP data, plus no-code record-count checks with relative dates (`-30d`, `-2m`)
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
