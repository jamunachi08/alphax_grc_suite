# Moving to GRC Suite 2.0 (master app)

## Upgrading to 2.12

Run `bench migrate`. The patch renames the workspace to **GRC**, cleans old product names out of stored seed text and sets the website to `/grc`. Then fill in **GRC Settings → Brand**.

| You run today | What to do |
|---|---|
| GRC Suite 1.x | `bench migrate`. The 2.0 patch back-fills the new audit links; new packs seed automatically. AlphaX Trust stays installed if you have it. |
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


## Upgrading to 2.6

Nothing to move by hand. `bench migrate` adds the new DocTypes and fields, sets the threat-intelligence defaults in GRC Settings, and seeds the ATT&CK catalogue, six journey templates and an example responsibility matrix (only what is missing; your edits are kept).

After the upgrade:
1. **Threat intelligence:** GRC Settings → Threat Intelligence → Sync Now. The site needs outbound access to the feed URLs (GitHub raw content for the known-exploited list, api.first.org for EPSS). Without internet, download the known-exploited JSON elsewhere and use Import KEV File.
2. **ATT&CK coverage:** on each control, add the ATT&CK mitigations it implements; on threats, add the techniques. The coverage matrix fills in from those links.
3. **Contracts:** existing third parties keep their contract end date; add Third-Party Contracts to track outsourcing, notice periods and safeguards. The third party's end date then follows its latest active contract.
4. Run the **Quality Scan** once and work through the Errors first.


## Upgrading to 2.7

`bench migrate` adds the demo-data DocTypes and the client field on context issues, interested parties and objectives. No data changes.

To present: Cockpit → menu → Load sector demo data, choose the sectors. Run GRC Settings → Threat Intelligence → Sync Now first (or afterwards) so the demo CVEs show as known exploited (P1). Remove the packs before going live.


## Upgrading to 2.8

`bench migrate` adds the Insight Post DocType and seeds the new frameworks, the ECC-2 → NCNICC crosswalk, the regulatory watch and six starter posts (only what is missing).

- Posting: Setup sidebar → Website and Insights → Insight Posts → New. Fill title, summary and content (Arabic optional), then Publish Now or Schedule.
- The public pages are /grc-insights and /grc-insights/<slug>. The product page /grc shows the three latest posts.
- Give the built-in Website Manager role to people who should write posts without wider GRC rights.

## Upgrading to 2.9

`bench migrate` (push to the Frappe Cloud branch). Migrate creates the 14 regulatory change DocTypes, the GRC Compliance Head role, 10 KSA regulators, 4 concurrence templates and the circular intake AI skill, and links existing regulatory watch items to their regulator. Existing data is not changed.

After migrate:
- Give the **GRC Compliance Head** role to the people who approve Not Applicable decisions and certify closure.
- Set the default approver for each department in the concurrence templates (Regulatory Change → Concurrence Templates). Requirements copy them when the template is chosen.
- Optional: turn on an AI provider to use "Propose Obligations from Circular". Every proposal must be confirmed by a person.

## Upgrading to 2.10

`bench migrate`. Migrate creates the new DocTypes and roles, registers the GRC Trust module again, and seeds the following, all switched off: ESG metrics, consent purposes, regulator sources and agents. Existing data is not changed.

After migrate:
- **Connectors**: create one per system under Automation and Agents → Evidence Connectors. The form shows the permissions each system needs. Run it once by hand before scheduling it.
- **Agents**: set an accountable person on each starter agent, choose its autonomy, then enable it. Remediation Planner starts as "Propose only".
- **Identity Security**: review the role list, then Apply Policy. Users in those roles must set up an authenticator app at their next sign-in. For single sign-on, register the redirect URL shown on the form with your identity provider first.
- **Regulatory Sources**: point each starter source at the regulator's publications listing page, check the link pattern with Scan Now, then enable it.
- **Trust Center**: enable it in GRC Trust Center Settings. If the separate AlphaX Trust app is also installed on the site, use only one of the two Trust Centers.

Known limits:
- Connectors are written against each vendor's published API and tested with recorded responses. Confirm each one against your own tenant on first run.
- SAML single sign-on is not included; Entra ID, Okta and Google use OpenID Connect instead.

## Upgrading to 2.11

`bench migrate` (Frappe Cloud installs the new signxml dependency from pyproject.toml during the build). For SAML: in Identity Security, paste the identity provider's sign-in URL, entity ID and signing certificate, and give the provider the assertion consumer service URL and metadata link shown there. Then send users to /api/method/alphax_grc_suite.sso.saml.login. Run Personal Data Discovery once from its list (Scan Now), then review the fields it finds and link them to processing activities.
