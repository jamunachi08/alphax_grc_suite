# Moving to AlphaX GRC Suite 2.0 (master app)

| You run today | What to do |
|---|---|
| AlphaX GRC Suite 1.x | `bench migrate`. The 2.0 patch back-fills the new audit links; new packs seed automatically. AlphaX Trust stays installed if you have it. |
| AlphaX GRC Maturity 1.1.x | Not part of the Suite. Keep running the separate `alphax_grc_maturity` app on its own site if you still need it. |
| AlphaX GRC 2.x (`alphax_grc`) | Install the Suite on a new site and import. Field mapping below. |
| GRC Pathway | Already part of AlphaX GRC 2.3+; nothing separate to move. |
| AlphaX GRC AI 0.1 | Re-create providers as **GRC AI Provider**; routing per client becomes **GRC AI Route** (client field). |

## AlphaX GRC 2.x → Suite 2.0 DocType map

| AlphaX GRC | Suite 2.0 |
|---|---|
| GRC Risk Register | GRC Risk (title, cause/event/consequence, 5x5 inherent and residual) |
| GRC Audit Finding | GRC Finding (condition, criteria, cause, effect, recommendation) |
| GRC Remediation Action / GRC Action Plan | GRC Action (reference GRC Finding) |
| GRC Control Library / GRC Control | GRC Control (mapped to every framework) |
| GRC Asset Inventory | GRC Asset |
| GRC Vendor / GRC Vendor Assessment | GRC Third Party / GRC Vendor Assessment |
| GRC Threat Catalogue | GRC Threat |
| GRC DPIA Record, GRC DSAR Request, GRC Privacy Processing Activity | GRC DPIA, GRC Data Subject Request, GRC Processing Activity |
| GRC CRQ Scenario | GRC Loss Scenario (FAIR + Monte Carlo) |
| GRC DR Plan | GRC Continuity Plan + GRC DR Test |
| Per-framework catalogs and controls (NCA ECC, ISO 22301/42001, NIST CSF, PDPL, GDPR) | GRC Framework + GRC Requirement + GRC Assessment |
| GRC Audit Workpaper, GRC IT Audit Program, GRC Risk Control Matrix | GRC Audit Workpaper, GRC Audit Procedure, GRC Auditable Entity (linked risks and controls) |
| GRC Policy Version | GRC Policy versions (`{code}-v{n}`) + decision ledger |
| GRC Evidence Connector / Fetcher / Run | GRC Check (External type) + `api.ingest.findings` |

Carried over unchanged (same names): client profile, consulting engagement and phases, project plans, implementation tasks, timesheets, team, KPIs, board report, report definitions, questionnaire templates and runs, Aramco, SAMA and NCA packs, evidence rules, global policy library, ISMS register, problem records, detection coverage, technology controls.


## Upgrading to 2.5: GRC Maturity removed

The migrate after updating to 2.5 saves every GRC Maturity record to a private file named `grc-maturity-backup-<date>-<time>.json` (File list), then deletes the module's tables, DocTypes, roles (GRC Maturity Manager, Consultant, Respondent), report, print format, workspace and sidebar. The /grc-register and /grc-assessment pages are gone. Portal users created for respondents are kept as Website Users with no GRC role.
