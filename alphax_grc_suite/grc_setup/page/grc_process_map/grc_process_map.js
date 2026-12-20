// AlphaX GRC Suite - GRC Process Map
// Interactive swimlane flow charts of the AlphaX GRC processes. Every step opens or creates its records,
// shows live open/overdue counts, and every CP-xx code explains the rule the system enforces at that point.

frappe.pages["grc-process-map"].on_page_load = function (wrapper) {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("GRC Process Map"), single_column: true });
	const state = { map: (location.hash || "").replace("#", "") || "audit" };
	page.set_secondary_action(__("Refresh"), () => gpm.render(page, state));
	page.add_inner_button(__("Open Cockpit"), () => frappe.set_route("grc-cockpit"));
	page.add_inner_button(__("Product Website"), () => window.open("/alphax-grc", "_blank"));
	gpm.render(page, state);
	$(window).off("hashchange.gpm").on("hashchange.gpm", () => {
		const m = (location.hash || "").replace("#", "");
		if (gpm.MAPS[m] && m !== state.map) { state.map = m; gpm.render(page, state); }
	});
};

const gpm = {};

gpm.RULES = {
	"CP-01": "Every risk factor rating needs cited evidence; overriding an AI-suggested rating needs a reason; the CAE or an audit manager approves the entity rating.",
	"CP-02": "Only the Chief Audit Executive records the plan as approved. After approval, every audit added or removed needs a change record (trigger and reason) and the plan version goes up.",
	"CP-03": "Launch is blocked until objectives, scope, criteria, engagement risks, an engagement lead, independence confirmations, a work programme and the engagement letter are in place, plus CAE approval when required in GRC Settings.",
	"CP-04": "Sample sizes come from attribute or monetary-unit formulas. Data analytics run with the user's own permissions, accept only field-checked filters and block sensitive DocTypes.",
	"CP-05": "The preparer cannot sign off their own workpaper, open review notes block sign-off, and a signed-off workpaper is locked until an audit manager reopens it with a reason.",
	"CP-06": "A report cannot be issued until every finding has an agreed management action or a recorded risk acceptance.",
	"CP-07": "Audit manager review, then CAE approval (needs the overall conclusion), then issue. Accepted high or critical risk is escalated to the CAE and the committee.",
	"CP-08": "Audit-finding actions close only when the closure evidence is reviewed as Sufficient and verified by someone other than the owner. Extending a due date needs a reason and is counted.",
	"CP-09": "Failed checks and scheduled analytics raise monitoring alerts. An alert cannot close until it is classified and a decision is recorded.",
	"CP-10": "15 automated tests against the Global Internal Audit Standards; the conformance statement is approved by the CAE.",
	"CP-11": "A committee meeting cannot be held on a pack the CAE has not approved; decisions become tracked actions.",
	"CP-12": "A regulatory change cannot be marked implemented while its actions are still open.",
	"CP-13": "Risk acceptances last at most 12 months, only a GRC Manager approves them, and the requester cannot approve their own.",
	"CP-14": "The policy owner cannot approve their own policy; only published policies can be sent for acknowledgement.",
	"CP-15": "A personal data breach gets a notification deadline from detection (72 hours by default); it cannot close without the SDAIA notification time and a root cause.",
	"CP-16": "Standing down a continuity invocation needs lessons learned; achieved recovery time is compared with the BIA target.",
	"CP-17": "An incident routed to internal audit closes only after an auditor, independent of the lead and reporter, validates the resolution report.",
	"CP-18": "An assignee answers only the requirements assigned to them; anything short of fully implemented needs an explanation. Results copied from another framework never overwrite answers unless asked, and partial mappings prove at most Partially Implemented.",
	"CP-19": "Known-exploited vulnerabilities are P1 and their fix date is pulled forward to the catalogue due date; the quality scan raises an error while one stays open.",
	"CP-20": "The quality scan must show no errors before compliance is reported to management.",
	"CP-22": "An AI agent creates findings or actions on its own only when its autonomy is set to act within limits; every other record-creating step waits for a GRC Manager or the agent's accountable person, and every step is logged.",
	"CP-23": "A board resolution passes only with quorum and more votes for than against; each member votes once, a declared conflict is recorded as an abstention, and approved minutes are locked.",
	"CP-21": "A regulatory requirement moves one stage at a time and only when its gate passes. Not Applicable needs a compliance head's approval; department decisions, test sign-offs and evidence checks come from someone other than the maker. Closure is certified by a compliance head after a passed monitoring run, and a failed run reopens the requirement.",
};

const ICON = {
	board: '<path d="M3 5h18v11H3z"/><path d="M8 20h8M12 16v4"/>',
	cae: '<circle cx="12" cy="8" r="4"/><path d="M4 21c0-4 4-6 8-6s8 2 8 6"/><path d="M16 4l2-2"/>',
	team: '<circle cx="8" cy="9" r="3"/><circle cx="16" cy="9" r="3"/><path d="M2 20c0-3 3-5 6-5s6 2 6 5M12 20c0-3 3-5 6-5"/>',
	biz: '<path d="M4 21V7l8-4 8 4v14"/><path d="M9 21v-6h6v6"/>',
	sys: '<rect x="4" y="4" width="16" height="12" rx="2"/><path d="M9 20h6M12 16v4M8 10l2 2 4-4"/>',
	grc: '<path d="M12 3 4 6v6c0 5 3 8 8 9 5-1 8-4 8-9V6z"/>',
	owner: '<path d="M4 4h12l4 4v12H4z"/><path d="M8 12l3 3 5-6"/>',
	staff: '<circle cx="12" cy="7" r="4"/><path d="M5 21c0-4 3-6 7-6s7 2 7 6"/>',
	ir: '<path d="M12 3 2 20h20z"/><path d="M12 10v4M12 17v.5"/>',
	audit: '<circle cx="11" cy="11" r="6"/><path d="M20 20l-4.5-4.5"/>',
};

const LANE_COLOURS = [
	{ tint: "#e3ecf7", strong: "#f3f7fc", border: "#0b2e55", text: "#0b2e55" },
	{ tint: "#ddf1ea", strong: "#f0f9f5", border: "#1f8a70", text: "#0f4d3e" },
	{ tint: "#fdeedd", strong: "#fff8f0", border: "#b8620e", text: "#6b3605" },
	{ tint: "#ece7fa", strong: "#f7f4fd", border: "#5b3fb5", text: "#35226f" },
	{ tint: "#e2f3f7", strong: "#f1f9fb", border: "#167d93", text: "#0c4552" },
];

// A step: { id, lane, row, kind: start|end|step|decision|note, title, desc, links: [[label, doctype or route, type]], ai }
// link type: undefined = DocType (list + create), "report", "page", "url"
gpm.MAPS = {
	audit: {
		label: "Internal audit",
		title: "Internal Audit Lifecycle",
		subtitle: "From the audit universe to the committee pack, aligned with the Global Internal Audit Standards (2024)",
		lanes: [["board", "Audit Committee and Board"], ["cae", "Chief Audit Executive and Audit Managers"], ["team", "Internal Audit Team"],
			["biz", "Auditee and Management"], ["sys", "System and AI"]],
		nodes: [
			{ id: "start", lane: 3, row: 1, kind: "start", title: "Start" },
			{ id: "a1", lane: 3, row: 2, kind: "step", num: 1, title: "Build the audit universe and rate risk",
				desc: "Weighted risk factors with cited evidence, assurance map, rotation",
				links: [["Auditable Entities", "GRC Auditable Entity"], ["Risk Factors", "GRC Audit Risk Factor"], ["Universe Coverage", "GRC Audit Universe Coverage", "report"]],
				ai: "suggests factor ratings with citations" },
			{ id: "a2", lane: 2, row: 3, kind: "step", num: 2, title: "Approve entity ratings", desc: "CP-01",
				links: [["Auditable Entities", "GRC Auditable Entity"]] },
			{ id: "a3", lane: 2, row: 4, kind: "step", num: 3, title: "Generate the risk-based audit plan",
				desc: "Annual or multi-year, with a reason per audit and capacity check (CP-02)",
				links: [["Audit Plans", "GRC Audit Plan"], ["Resource Utilisation", "GRC Audit Resource Utilisation", "report"]], ai: "drafts the plan rationale" },
			{ id: "d1", lane: 1, row: 5, kind: "decision", title: "Committee\napproves plan?" },
			{ id: "n1", lane: 2, row: 5, kind: "note", title: "Revise plan, scope or resources" },
			{ id: "a4", lane: 3, row: 6, kind: "step", num: 4, title: "Set up the engagement",
				desc: "Objectives, scope, criteria, team independence, memo and letter",
				links: [["Engagements", "GRC Audit Engagement"], ["Interviews", "GRC Audit Interview"]], ai: "drafts scope, memo and letter" },
			{ id: "a5", lane: 3, row: 7, kind: "step", num: 5, title: "Build work programme and evidence requests",
				desc: "Procedures per control, first evidence requests on day one",
				links: [["Procedures", "GRC Audit Procedure"], ["Evidence Requests", "GRC Evidence Request"]] },
			{ id: "d2", lane: 2, row: 8, kind: "decision", title: "Launch\ncheckpoint met?" },
			{ id: "n2", lane: 3, row: 8, kind: "note", title: "Complete set-up and get CAE approval (CP-03)" },
			{ id: "a6", lane: 4, row: 9, kind: "step", num: 6, title: "Provide evidence and self-assessments",
				desc: "Auditees answer requests and questionnaires",
				links: [["Evidence Requests", "GRC Evidence Request"], ["Evidence", "GRC Evidence"], ["Self-Assessments", "GRC Self Assessment"]] },
			{ id: "a7", lane: 3, row: 10, kind: "step", num: 7, title: "Test controls and analyse full populations",
				desc: "Design review, sampling, ERP analytics (CP-04)",
				links: [["Procedures", "GRC Audit Procedure"], ["Data Analytics", "GRC Audit Analytic"], ["Control Tests", "GRC Control Test"]],
				ai: "derives test steps and data filters" },
			{ id: "a8", lane: 3, row: 11, kind: "step", num: 8, title: "Document workpapers", desc: "Evidence, tickmarks, conclusions (CP-05)",
				links: [["Workpapers", "GRC Audit Workpaper"]], ai: "QA checks completeness" },
			{ id: "d3", lane: 2, row: 12, kind: "decision", title: "Review notes\ncleared?" },
			{ id: "n3", lane: 3, row: 12, kind: "note", title: "Respond to review notes" },
			{ id: "a9", lane: 3, row: 13, kind: "step", num: 9, title: "Raise findings",
				desc: "Condition, criteria, cause, effect, root cause and theme",
				links: [["Findings", "GRC Finding"], ["Finding Themes", "GRC Finding Themes", "report"]], ai: "drafts observations" },
			{ id: "a10", lane: 4, row: 14, kind: "step", num: 10, title: "Agree management action plans",
				desc: "Owner, due date, or formal risk acceptance (CP-06)",
				links: [["Actions", "GRC Action"], ["Risk Acceptances", "GRC Risk Acceptance"]] },
			{ id: "a11", lane: 2, row: 15, kind: "step", num: 11, title: "Review, approve and issue the report",
				desc: "Manager review, CAE approval, bilingual report (CP-07)",
				links: [["Audit Reports", "GRC Audit Report"]], ai: "drafts, edits and translates" },
			{ id: "a12", lane: 4, row: 16, kind: "step", num: 12, title: "Implement actions; closure verified on evidence",
				desc: "Extensions tracked, escalation on overdue (CP-08)",
				links: [["Actions", "GRC Action"], ["Closure Rate", "GRC Action Closure Rate", "report"]], ai: "reviews closure evidence" },
			{ id: "a13", lane: 5, row: 17, kind: "step", num: 13, title: "Monitor continuously between audits",
				desc: "Checks, scheduled analytics, KRI forecasts (CP-09)",
				links: [["Monitoring Alerts", "GRC Monitoring Alert"], ["Checks", "GRC Check"], ["KRI Forecast", "GRC KRI Forecast", "report"]],
				ai: "triages alerts" },
			{ id: "a14", lane: 2, row: 18, kind: "step", num: 14, title: "Quality review against GIAS",
				desc: "Engagement and periodic reviews (CP-10)",
				links: [["QA Reviews", "GRC QA Review"], ["GIAS Conformance", "GRC GIAS Conformance", "report"]] },
			{ id: "a15", lane: 1, row: 19, kind: "step", num: 15, title: "Committee pack, decisions and oversight",
				desc: "Live pack, quarter comparison, Domain III items (CP-11)",
				links: [["Committee Meetings", "GRC Audit Committee Meeting"], ["Board Oversight", "GRC Board Oversight Item"]],
				ai: "drafts narrative and likely questions" },
			{ id: "end", lane: 1, row: 20, kind: "end", title: "Next cycle" },
			{ id: "n4", lane: 3, row: 21, kind: "note", title: "Findings, incidents and alerts re-rate the universe",
				links: [["Auditable Entities", "GRC Auditable Entity"]] },
		],
		edges: [["start", "a1"], ["a1", "a2"], ["a2", "a3"], ["a3", "d1"],
			["d1", "n1", { label: "No", route: "side" }], ["n1", "a3", { route: "back" }],
			["d1", "a4", { label: "Yes" }], ["a4", "a5"], ["a5", "d2"],
			["d2", "n2", { label: "No", route: "side" }], ["n2", "a4", { route: "back" }],
			["d2", "a6", { label: "Yes" }], ["a6", "a7"], ["a7", "a8"],
			["a8", "d3"], ["d3", "n3", { label: "No", route: "side" }], ["n3", "a8", { route: "back" }],
			["d3", "a9", { label: "Yes" }], ["a9", "a10"], ["a10", "a11"],
			["a11", "a12"], ["a12", "a13"], ["a13", "a14"],
			["a14", "a15"], ["a15", "end"], ["end", "n4", { label: "feeds the next cycle", dashed: 1 }]],
		outputs: [
			["Plan", 0, [["Rated audit universe", "GRC Auditable Entity"], ["Approved audit plan", "GRC Audit Plan"]]],
			["Set-up", 1, [["Scoping memo and letter", "GRC Audit Engagement"], ["Work programme", "GRC Audit Procedure"]]],
			["Fieldwork", 2, [["Signed-off workpapers", "GRC Audit Workpaper"], ["Analytics results", "GRC Audit Analytic"]]],
			["Report", 3, [["Issued audit report", "GRC Audit Report"], ["Agreed action plans", "GRC Action"]]],
			["Assurance", 4, [["QA conformance statement", "GRC QA Review"], ["Committee pack", "GRC Audit Committee Meeting"]]],
		],
	},
	risk: {
		label: "Risk and compliance",
		title: "Risk and Compliance Cycle",
		subtitle: "Obligations, risks, controls, policies and evidence in one loop, reported to the board",
		lanes: [["board", "Board and Risk Committee"], ["grc", "GRC and Risk Team"], ["owner", "Risk and Control Owners"],
			["staff", "Employees and Third Parties"], ["sys", "System and AI"]],
		nodes: [
			{ id: "start", lane: 2, row: 1, kind: "start", title: "Start" },
			{ id: "r1", lane: 2, row: 2, kind: "step", num: 1, title: "Load frameworks and obligations",
				desc: "NCA ECC, SAMA, PDPL, ISO, COSO and more, one control library",
				links: [["Frameworks", "GRC Framework"], ["Recurring Obligations", "GRC Recurring Obligation"], ["Framework Crosswalks", "GRC Requirement Mapping Set"],
					["Context Issues", "GRC Context Issue"], ["Interested Parties", "GRC Interested Party"], ["Journeys", "GRC Journey"]] },
			{ id: "r2", lane: 5, row: 3, kind: "step", num: 2, title: "Track regulatory change",
				desc: "Circular to obligations, delivery, sign-offs and certified closure (CP-12, CP-21)",
				links: [["Regulatory Changes", "GRC Regulatory Change"], ["Regulatory Requirements", "GRC Compliance Requirement"],
					["Regulator Submissions", "GRC Regulatory Submission"], ["Clause Traceability", "GRC Clause Traceability", "report"],
					["Regulatory Sources", "GRC Regulatory Source"]],
				ai: "scans regulator sites, assesses impact and proposes obligations from the circular" },
			{ id: "r3", lane: 3, row: 4, kind: "step", num: 3, title: "Identify and assess risks",
				desc: "5x5 inherent and residual, emerging risks, KRIs",
				links: [["Risks", "GRC Risk"], ["Emerging Risks", "GRC Emerging Risk"], ["KRIs", "GRC KRI"]], ai: "rewrites and rates risk statements" },
			{ id: "d1", lane: 2, row: 5, kind: "decision", title: "Within\nappetite?" },
			{ id: "n1", lane: 3, row: 6, kind: "note", title: "Treat the risk, or accept it formally (CP-13)",
				links: [["Actions", "GRC Action"], ["Risk Acceptances", "GRC Risk Acceptance"]] },
			{ id: "r4", lane: 3, row: 7, kind: "step", num: 4, title: "Design and map controls",
				desc: "One control satisfies many frameworks",
				links: [["Controls", "GRC Control"], ["Responsibility Matrices", "GRC Responsibility Matrix"], ["ATT&CK Coverage Matrix", "grc-attack-matrix", "page"]] },
			{ id: "r5", lane: 2, row: 8, kind: "step", num: 5, title: "Approve and publish policies", desc: "Review, approval, versions (CP-14)",
				links: [["Policies", "GRC Policy"], ["Global Policy Library", "GRC Global Policy"]], ai: "drafts policy text" },
			{ id: "r6", lane: 4, row: 9, kind: "step", num: 6, title: "Acknowledge policies and complete training",
				desc: "Per employee, tracked to completion",
				links: [["Acknowledgements", "GRC Policy Acknowledgement"]] },
			{ id: "r7", lane: 3, row: 10, kind: "step", num: 7, title: "Collect and refresh evidence",
				desc: "Integrity-hashed, expiry tracked, collected by connectors",
				links: [["Evidence", "GRC Evidence"], ["Evidence Requests", "GRC Evidence Request"], ["Evidence Connectors", "GRC Connector"]],
				ai: "pre-reviews evidence; the evidence collector agent refreshes it" },
			{ id: "r8", lane: 5, row: 11, kind: "step", num: 8, title: "Run automated checks and KRI readings",
				desc: "ERP data and connected systems tested on schedule (CP-22)",
				ai: "agents watch controls, chase owners and plan remediation",
				links: [["Checks", "GRC Check"], ["AI Agents", "GRC Agent"], ["Agent Runs", "GRC Agent Run"], ["Evidence Rules", "GRC Evidence Rule"], ["KRI Forecast", "GRC KRI Forecast", "report"],
					["Quality Scan", "grc-quality-scan", "page"]] },
			{ id: "r9", lane: 4, row: 12, kind: "step", num: 9, title: "Assess third parties",
				desc: "Questionnaires, tiering, reviews",
				links: [["Third Parties", "GRC Third Party"], ["Vendor Assessments", "GRC Vendor Assessment"], ["Third-Party Contracts", "GRC Third Party Contract"],
					["Outsourcing Register", "GRC Outsourcing Register", "report"]] },
			{ id: "r10", lane: 2, row: 13, kind: "step", num: 10, title: "Assess compliance and close gaps",
				desc: "Campaigns across entities, owners answer their own requirements (CP-18)",
				links: [["Assessments", "GRC Assessment"], ["Assessment Campaigns", "GRC Assessment Campaign"], ["My Requirements", "grc-my-requirements", "page"],
					["Findings", "GRC Finding"]] },
			{ id: "r11", lane: 1, row: 14, kind: "step", num: 11, title: "Management review and board reporting",
				desc: "Posture, appetite breaches, board decisions and ESG (CP-23)",
				links: [["Board Meetings", "GRC Board Meeting"], ["Board Resolutions", "GRC Board Resolution"], ["ESG Reports", "GRC ESG Report"],
					["Trust Center", "GRC Trust Center Settings"], ["Management Reviews", "GRC Management Review"], ["Security Objectives", "GRC Security Objective"], ["Board Reports", "GRC Board Report"],
					["Cockpit", "grc-cockpit", "page"]] },
			{ id: "end", lane: 1, row: 15, kind: "end", title: "Next cycle" },
		],
		edges: [["start", "r1"], ["r1", "r2", { route: "side" }], ["r2", "r3", { route: "elbow" }], ["r3", "d1", { route: "elbow" }],
			["d1", "n1", { label: "No", route: "exit" }], ["n1", "r4"], ["d1", "r4", { label: "Yes", route: "drop" }],
			["r4", "r5", { route: "elbow" }], ["r5", "r6", { route: "elbow" }], ["r6", "r7", { route: "elbow" }],
			["r7", "r8", { route: "side" }], ["r8", "r9", { route: "elbow" }], ["r9", "r10", { route: "elbow" }],
			["r10", "r11", { route: "side" }], ["r11", "end"]],
		outputs: [
			["Obligations", 1, [["Framework library", "GRC Framework"], ["Change register", "GRC Regulatory Change"]]],
			["Risk", 2, [["Risk register", "GRC Risk"], ["Treatment actions", "GRC Action"]]],
			["Control", 2, [["Control library", "GRC Control"], ["Evidence", "GRC Evidence"]]],
			["People", 3, [["Policy acknowledgements", "GRC Policy Acknowledgement"], ["Third-party assessments", "GRC Vendor Assessment"]]],
			["Reporting", 0, [["Compliance assessments", "GRC Assessment"], ["Board report", "GRC Board Report"]]],
		],
	},
	incident: {
		label: "Incident and continuity",
		title: "Incident and Business Continuity",
		subtitle: "From the first report to validated closure, with PDPL clocks and continuity plans",
		lanes: [["board", "Crisis and Senior Management"], ["grc", "GRC Team and DPO"], ["ir", "Incident Response Team"],
			["staff", "Employees (reporters)"], ["audit", "Internal Audit"]],
		nodes: [
			{ id: "start", lane: 4, row: 1, kind: "start", title: "Start" },
			{ id: "i1", lane: 4, row: 2, kind: "step", num: 1, title: "Report the incident",
				desc: "From the portal or desk, any device",
				links: [["Report form", "/report-incident", "url"], ["Incidents", "GRC Incident"]] },
			{ id: "i2", lane: 3, row: 3, kind: "step", num: 2, title: "Triage type and severity", desc: "Assign the incident lead",
				links: [["Incidents", "GRC Incident"]] },
			{ id: "d1", lane: 2, row: 4, kind: "decision", title: "Personal data\ninvolved?" },
			{ id: "n1", lane: 2, row: 5, kind: "note", title: "Notify SDAIA within the deadline, NCA where required (CP-15)",
				links: [["Incidents", "GRC Incident"], ["Data Subject Requests", "GRC Data Subject Request"], ["Consent Records", "GRC Consent Record"]] },
			{ id: "i3", lane: 3, row: 6, kind: "step", num: 3, title: "Contain, eradicate and recover", desc: "Timeline kept on the incident",
				links: [["Incidents", "GRC Incident"]] },
			{ id: "d2", lane: 1, row: 7, kind: "decision", title: "Invoke\ncontinuity plan?" },
			{ id: "n2", lane: 1, row: 8, kind: "note", title: "Invoke the BCP and log the timeline (CP-16)",
				links: [["Invocations", "GRC Continuity Invocation"], ["Continuity Plans", "GRC Continuity Plan"]] },
			{ id: "i4", lane: 3, row: 9, kind: "step", num: 4, title: "Write the resolution report", desc: "Root cause and corrective actions",
				links: [["Incidents", "GRC Incident"], ["Actions", "GRC Action"]] },
			{ id: "d3", lane: 5, row: 10, kind: "decision", title: "Routed to\ninternal audit?" },
			{ id: "n3", lane: 5, row: 11, kind: "note", title: "Validate the resolution independently (CP-17)",
				links: [["Incidents", "GRC Incident"]] },
			{ id: "i5", lane: 2, row: 12, kind: "step", num: 5, title: "Close and capture lessons",
				desc: "Lessons feed risks, findings and the audit universe",
				links: [["Risks", "GRC Risk"], ["Findings", "GRC Finding"]] },
			{ id: "i6", lane: 2, row: 13, kind: "step", num: 6, title: "Keep continuity plans tested",
				desc: "BIA, RTO and RPO, DR tests and exercises",
				links: [["Impact Analyses", "GRC Business Impact Analysis"], ["DR Tests", "GRC DR Test"], ["Exercises", "GRC Exercise"]] },
			{ id: "end", lane: 2, row: 14, kind: "end", title: "End" },
		],
		edges: [["start", "i1"], ["i1", "i2", { route: "side" }], ["i2", "d1", { route: "elbow" }],
			["d1", "n1", { label: "Yes" }], ["n1", "i3", { route: "elbow" }], ["d1", "i3", { label: "No", route: "exit" }],
			["i3", "d2", { route: "elbow" }], ["d2", "n2", { label: "Yes" }], ["n2", "i4", { route: "elbow" }],
			["d2", "i4", { label: "No", route: "exit" }], ["i4", "d3", { route: "elbow" }], ["d3", "n3", { label: "Yes" }],
			["n3", "i5", { route: "elbow" }], ["d3", "i5", { label: "No", route: "exit" }], ["i5", "i6"], ["i6", "end"]],
		outputs: [
			["Report", 3, [["Incident record", "GRC Incident"]]],
			["Notify", 1, [["Regulator notification times", "GRC Incident"]]],
			["Recover", 2, [["Invocation timeline and RTO", "GRC Continuity Invocation"]]],
			["Validate", 4, [["Validated resolution", "GRC Incident"]]],
			["Improve", 0, [["Tested plans", "GRC Continuity Plan"], ["Lessons as risks", "GRC Risk"]]],
		],
	},
	threat: {
		label: "Threat-informed defence",
		title: "Threat-Informed Defence",
		subtitle: "Live exploit intelligence and MITRE ATT&CK® drive which controls to build and which vulnerabilities to fix first",
		lanes: [["board", "CISO and Management"], ["grc", "GRC and Risk Team"], ["ir", "Security Operations"],
			["owner", "Asset and Control Owners"], ["sys", "System and AI"]],
		nodes: [
			{ id: "start", lane: 5, row: 1, kind: "start", title: "Start" },
			{ id: "t1", lane: 5, row: 2, kind: "step", num: 1, title: "Sync threat intelligence",
				desc: "Known-exploited list and EPSS weekly; ATT&CK catalogue",
				links: [["Security Advisories", "GRC Security Advisory"], ["ATT&CK Techniques", "GRC ATTACK Technique"]] },
			{ id: "t2", lane: 2, row: 3, kind: "step", num: 2, title: "Link threats to ATT&CK techniques",
				desc: "Your threat register in the attacker's terms",
				links: [["Threats", "GRC Threat"], ["Risks", "GRC Risk"]] },
			{ id: "t3", lane: 4, row: 4, kind: "step", num: 3, title: "Map controls to ATT&CK mitigations",
				desc: "Which mitigations each control implements",
				links: [["Controls", "GRC Control"], ["ATT&CK Mitigations", "GRC ATTACK Mitigation"]] },
			{ id: "t4", lane: 2, row: 5, kind: "step", num: 4, title: "Review coverage gaps",
				desc: "Techniques with no implemented mitigation",
				links: [["ATT&CK Coverage Matrix", "grc-attack-matrix", "page"], ["ATT&CK Coverage", "GRC ATTACK Coverage", "report"]] },
			{ id: "d1", lane: 1, row: 6, kind: "decision", title: "Threat techniques\nuncovered?" },
			{ id: "n1", lane: 4, row: 7, kind: "note", title: "Add or strengthen controls, or accept the risk",
				links: [["Actions", "GRC Action"], ["Risk Acceptances", "GRC Risk Acceptance"]] },
			{ id: "t5", lane: 3, row: 8, kind: "step", num: 5, title: "Import and prioritise vulnerabilities",
				desc: "P1 to P4 from exploitation, EPSS, CVSS and asset criticality",
				links: [["Vulnerabilities", "GRC Vulnerability"], ["Assets", "GRC Asset"]] },
			{ id: "d2", lane: 3, row: 9, kind: "decision", title: "Known\nexploited (P1)?" },
			{ id: "n2", lane: 3, row: 10, kind: "note", title: "Fix by the catalogue due date (CP-19)" },
			{ id: "t6", lane: 4, row: 11, kind: "step", num: 6, title: "Remediate and verify",
				desc: "Patch, re-scan, close with evidence",
				links: [["Vulnerabilities", "GRC Vulnerability"], ["Evidence", "GRC Evidence"]] },
			{ id: "t7", lane: 5, row: 12, kind: "step", num: 7, title: "Run the quality scan",
				desc: "Open KEV items, stale evidence, ownerless assets (CP-20)",
				links: [["Quality Scan", "grc-quality-scan", "page"]] },
			{ id: "t8", lane: 1, row: 13, kind: "step", num: 8, title: "Report threat posture",
				desc: "Coverage, P1 backlog, trends",
				links: [["Board Reports", "GRC Board Report"], ["Cockpit", "grc-cockpit", "page"]] },
			{ id: "end", lane: 1, row: 14, kind: "end", title: "Next cycle" },
		],
		edges: [["start", "t1"], ["t1", "t2", { route: "elbow" }], ["t2", "t3", { route: "elbow" }], ["t3", "t4", { route: "elbow" }],
			["t4", "d1", { route: "elbow" }], ["d1", "n1", { label: "Yes", route: "exit" }], ["n1", "t5", { route: "elbow" }],
			["d1", "t5", { label: "No", route: "drop" }], ["t5", "d2"], ["d2", "n2", { label: "Yes" }], ["n2", "t6", { route: "elbow" }],
			["d2", "t6", { label: "No", route: "exit" }], ["t6", "t7", { route: "elbow" }], ["t7", "t8", { route: "elbow" }], ["t8", "end"]],
		outputs: [
			["Intelligence", 4, [["Advisories with KEV and EPSS", "GRC Security Advisory"]]],
			["Coverage", 1, [["Threat register in ATT&CK terms", "GRC Threat"], ["Controls with mitigations", "GRC Control"]]],
			["Remediation", 2, [["Prioritised vulnerabilities", "GRC Vulnerability"]]],
			["Assurance", 0, [["Board report", "GRC Board Report"]]],
		],
	},
};

gpm.esc = (s) => frappe.utils.escape_html(s == null ? "" : String(s));

gpm.rules = (text) => gpm.esc(text).replace(/CP-\d{2}/g, (code) => {
	const tip = gpm.RULES[code];
	return tip ? `<span class="gpm-cp" tabindex="0">${code}<span class="gpm-tip" role="tooltip"><b>${code}</b> ${gpm.esc(__(tip))}</span></span>` : code;
});

gpm.href = (target, type) => {
	if (type === "report") return `/app/query-report/${encodeURIComponent(target)}`;
	if (type === "page") return `/app/${target}`;
	if (type === "url") return target;
	return `/app/${frappe.router.slug(target)}`;
};

gpm.chips = (links, counts) => (links || []).map(([label, target, type]) => {
	const main = `<a href="${gpm.href(target, type)}" ${type === "url" ? 'target="_blank" rel="noopener"' : ""}>${gpm.esc(__(label))}</a>`;
	if (type) return `<span class="gpm-chip gpm-chip-alt">${main}</span>`;
	const c = counts[target] || {};
	let badge = "";
	if (c.overdue) badge = `<span class="gpm-badge gpm-bad" title="${__("Overdue")}">${c.overdue}</span>`;
	else if (c.open) badge = `<span class="gpm-badge" title="${__("Open")}">${c.open}</span>`;
	const add = c.can_create ? `<a class="gpm-new" href="/app/${frappe.router.slug(target)}/new" title="${__("Create new")}" aria-label="${__("Create new")} ${gpm.esc(__(label))}">+</a>` : "";
	return `<span class="gpm-chip">${main}${badge}${add}</span>`;
}).join("");

gpm.node = (n, lane, counts) => {
	const pos = `grid-column:${n.lane};grid-row:${n.row}`;
	if (n.kind === "start" || n.kind === "end")
		return `<div class="gpm-node gpm-pill gpm-${n.kind}" id="gpm-${n.id}" style="${pos}">${gpm.esc(__(n.title))}</div>`;
	if (n.kind === "decision")
		return `<div class="gpm-node gpm-dwrap" id="gpm-${n.id}" style="${pos}"><div class="gpm-decision" style="border-color:${lane.border};background:${lane.strong}">
			<span style="color:${lane.text}">${gpm.esc(__(n.title)).replace(/\n/g, "<br>")}</span></div></div>`;
	if (n.kind === "note")
		return `<div class="gpm-node gpm-note" id="gpm-${n.id}" style="${pos};border-color:${lane.border};background:${lane.strong};color:${lane.text}">
			${gpm.rules(__(n.title))}${n.links ? `<div class="gpm-links">${gpm.chips(n.links, counts)}</div>` : ""}</div>`;
	return `<div class="gpm-node gpm-step" id="gpm-${n.id}" style="${pos};border-color:${lane.border};background:${lane.tint}">
		<div class="gpm-step-title" style="color:${lane.text}"><span class="gpm-num" style="background:${lane.border}">${n.num}</span>${gpm.esc(__(n.title))}</div>
		${n.desc ? `<div class="gpm-step-desc" style="color:${lane.text}">${gpm.rules(__(n.desc))}</div>` : ""}
		<div class="gpm-links">${gpm.chips(n.links, counts)}</div>
		${n.ai ? `<div class="gpm-ai">${__("AI assist")}: ${gpm.esc(__(n.ai))}</div>` : ""}
	</div>`;
};

gpm.render = function (page, state) {
	const map = gpm.MAPS[state.map] || gpm.MAPS.audit;
	const doctypes = [];
	map.nodes.forEach((n) => (n.links || []).forEach(([, t, type]) => { if (!type) doctypes.push(t); }));
	map.outputs.forEach((o) => o[2].forEach(([, t]) => doctypes.push(t)));
	frappe.xcall("alphax_grc_suite.api.process_map.get_counts", { doctypes: [...new Set(doctypes)] })
		.then((counts) => gpm.draw(page, state, map, counts || {}))
		.catch(() => gpm.draw(page, state, map, {}));
};

gpm.draw = function (page, state, map, counts) {
	const lanes = map.lanes.map(([icon, label], i) => ({ icon, label, ...LANE_COLOURS[i] }));
	const rows = Math.max(...map.nodes.map((n) => n.row)) + 1;
	const tabs = Object.entries(gpm.MAPS).map(([k, m]) =>
		`<button class="gpm-tab${k === state.map ? " active" : ""}" data-map="${k}" aria-pressed="${k === state.map}">${gpm.esc(__(m.label))}</button>`).join("");
	const heads = lanes.map((l) => `<div class="gpm-head" style="background:${l.tint};color:${l.text};border-color:${l.border}">
		<svg viewBox="0 0 24 24" aria-hidden="true" style="stroke:${l.border}">${ICON[l.icon]}</svg>${gpm.esc(__(l.label))}</div>`).join("");
	const bgs = lanes.map((l, i) => `<div class="gpm-lane" style="grid-column:${i + 1};grid-row:1 / ${rows};background:${l.strong}"></div>`).join("");
	const nodes = map.nodes.map((n) => gpm.node(n, lanes[n.lane - 1], counts)).join("");
	const outputs = map.outputs.map(([title, li, items], i) => {
		const l = lanes[li];
		return `<div class="gpm-out" style="background:${l.tint};border-color:${l.border}">
			<div class="gpm-out-title" style="color:${l.text}"><span class="gpm-num" style="background:${l.border}">${i + 1}</span>${gpm.esc(__(title))}</div>
			${items.map(([label, dt]) => `<a class="gpm-out-item" style="color:${l.text}" href="${gpm.href(dt)}">${gpm.esc(__(label))}</a>`).join("")}</div>`;
	}).join("");
	const attention = Object.values(counts).reduce((a, c) => a + (c.overdue || 0), 0);

	$(page.body).html(`
	<style>
		.gpm{padding:6px 2px 40px}
		.gpm-top{display:flex;flex-wrap:wrap;gap:12px;align-items:flex-end;justify-content:space-between;margin-bottom:14px}
		.gpm-title{font-size:22px;font-weight:700;color:var(--heading-color,#0b2e55);margin:0}
		.gpm-sub{font-size:13px;color:var(--text-muted);margin-top:2px}
		.gpm-tabs{display:flex;flex-wrap:wrap;gap:6px}
		.gpm-tab{border:1.5px solid #1f8a70;background:transparent;color:var(--text-color);border-radius:999px;padding:6px 14px;font-size:13px;font-weight:600;cursor:pointer;min-height:34px}
		.gpm-tab.active{background:#1f8a70;color:#fff}
		.gpm-legend{display:flex;flex-wrap:wrap;gap:14px;font-size:12px;color:var(--text-muted);margin:0 0 10px}
		.gpm-legend b{color:var(--text-color)}
		.gpm-scroll{overflow-x:auto;padding-bottom:6px}
		.gpm-heads,.gpm-grid,.gpm-outs{display:grid;grid-template-columns:repeat(5,minmax(200px,1fr));column-gap:10px;min-width:1080px}
		.gpm-head{display:flex;flex-direction:column;align-items:center;gap:4px;padding:10px 8px;border-radius:8px 8px 0 0;border-top:3px solid;font-weight:700;font-size:12.5px;text-align:center;position:sticky;top:0;z-index:3}
		.gpm-head svg{width:24px;height:24px;fill:none;stroke-width:1.8;stroke-linecap:round;stroke-linejoin:round}
		.gpm-grid{position:relative;grid-auto-rows:minmax(48px,auto);row-gap:30px;padding:24px 0 14px}
		.gpm-lane{border-radius:0 0 8px 8px}
		.gpm-node{position:relative;z-index:2;align-self:center;justify-self:center;width:92%}
		.gpm-step{border:1.5px solid;border-radius:10px;padding:8px 10px;box-shadow:0 1px 3px rgba(0,0,0,.1);text-align:center}
		.gpm-step-title{font-weight:700;font-size:12.5px;line-height:1.3;display:flex;gap:6px;align-items:flex-start;justify-content:center;text-align:start}
		.gpm-num{color:#fff;border-radius:50%;min-width:20px;height:20px;display:inline-flex;align-items:center;justify-content:center;font-size:11px;flex:none}
		.gpm-step-desc{font-size:11px;margin:4px 0 6px;opacity:.92}
		.gpm-ai{font-size:10.5px;margin-top:6px;color:#0c4552;background:#fff;border:1px dashed #167d93;border-radius:6px;padding:2px 6px;display:inline-block}
		.gpm-note{border:1.5px dashed;border-radius:10px;padding:7px 10px;font-size:11.5px;font-weight:700;text-align:center;width:82%}
		.gpm-links{display:flex;flex-wrap:wrap;gap:4px;justify-content:center;margin-top:4px}
		.gpm-chip{display:inline-flex;align-items:center;border:1px solid rgba(0,0,0,.18);border-radius:999px;overflow:hidden;font-size:11px;background:#fff}
		.gpm-chip a{padding:2px 8px;text-decoration:none;font-weight:600;color:#12202f}
		.gpm-chip-alt{border-style:dashed}
		.gpm-chip a.gpm-new{border-inline-start:1px solid rgba(0,0,0,.18);font-weight:800;padding:2px 7px}
		.gpm-chip a:hover,.gpm-chip a:focus-visible{background:rgba(0,0,0,.07)}
		.gpm-badge{background:#0b2e55;color:#fff;border-radius:999px;font-size:10px;font-weight:700;padding:0 6px;margin-inline-end:4px;line-height:16px}
		.gpm-bad{background:#d64527}
		.gpm-pill{color:#fff;font-weight:700;text-align:center;border-radius:999px;padding:8px 0;width:130px;box-shadow:0 1px 3px rgba(0,0,0,.15)}
		.gpm-start{background:#1f8a70}.gpm-end{background:#0b2e55}
		.gpm-dwrap{display:flex;justify-content:center;align-items:center;height:156px}
		.gpm-decision{width:108px;height:108px;border:1.5px solid;transform:rotate(45deg);border-radius:10px;display:flex;align-items:center;justify-content:center;box-shadow:0 1px 3px rgba(0,0,0,.1)}
		.gpm-decision span{transform:rotate(-45deg);font-size:11px;font-weight:700;text-align:center;line-height:1.25}
		.gpm-svg{position:absolute;inset:0;width:100%;height:100%;z-index:1;pointer-events:none;overflow:visible}
		.gpm-label{font-size:10.5px;font-weight:800;fill:#333;paint-order:stroke;stroke:#fff;stroke-width:3.5px}
		.gpm-outs-title{font-weight:700;font-size:13px;margin:18px 2px 8px;color:var(--heading-color,#0b2e55)}
		.gpm-out{border:1.5px solid;border-radius:10px;padding:10px;display:flex;flex-direction:column;gap:3px}
		.gpm-out-title{font-weight:700;font-size:12.5px;display:flex;align-items:center;gap:6px;margin-bottom:3px}
		.gpm-out-item{font-size:11.5px;text-decoration:none}.gpm-out-item:hover{text-decoration:underline}
		.gpm-foot{font-size:11.5px;color:var(--text-muted);margin-top:10px}
		.gpm-cp{border-bottom:1px dotted currentColor;cursor:help;position:relative;font-weight:700;white-space:nowrap;outline:none}
		.gpm-tip{display:none;position:absolute;left:50%;bottom:calc(100% + 8px);transform:translateX(-50%);width:260px;background:#12202f;color:#fff;font-size:11px;font-weight:400;line-height:1.45;padding:8px 10px;border-radius:8px;box-shadow:0 4px 14px rgba(0,0,0,.25);z-index:50;white-space:normal;text-align:start;pointer-events:none}
		.gpm-cp:hover .gpm-tip,.gpm-cp:focus .gpm-tip{display:block}
		:focus-visible{outline:2px solid #1f8a70;outline-offset:2px}
	</style>
	<div class="gpm">
		<div class="gpm-top">
			<div><h2 class="gpm-title">${gpm.esc(__(map.title))}</h2><div class="gpm-sub">${gpm.esc(__(map.subtitle))}</div></div>
			<div class="gpm-tabs" role="group" aria-label="${__("Process")}">${tabs}</div>
		</div>
		<div class="gpm-legend">
			<span><span class="gpm-badge">n</span> ${__("open records")}</span>
			<span><span class="gpm-badge gpm-bad">n</span> ${__("overdue")}</span>
			<span><b>+</b> ${__("create new")}</span>
			<span><b>CP-xx</b> ${__("checkpoint the system enforces (hover)")}</span>
			${attention ? `<span><b style="color:#d64527">${attention}</b> ${__("overdue items on this map")}</span>` : ""}
		</div>
		<div class="gpm-scroll">
			<div class="gpm-heads">${heads}</div>
			<div class="gpm-grid" id="gpm-grid">${bgs}
				<svg class="gpm-svg" id="gpm-svg"><defs><marker id="gpm-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0L10 5L0 10z" fill="#333"></path></marker></defs></svg>
				${nodes}
			</div>
			<div class="gpm-outs-title">${__("Key outputs at each stage")}</div>
			<div class="gpm-outs">${outputs}</div>
		</div>
		<div class="gpm-foot">${__("Counts respect your permissions and refresh with the Refresh button. Steps vary by engagement type and client.")}</div>
	</div>`);

	$(page.body).find(".gpm-tab").on("click", function () {
		state.map = $(this).data("map");
		history.replaceState(null, "", "#" + state.map);
		gpm.render(page, state);
	});
	const draw = () => gpm.edges(map);
	setTimeout(draw, 60);
	$(window).off("resize.gpm").on("resize.gpm", frappe.utils.debounce(draw, 150));
};

gpm.edges = function (map) {
	const grid = document.getElementById("gpm-grid");
	const svg = document.getElementById("gpm-svg");
	if (!grid || !svg) return;
	const g = grid.getBoundingClientRect();
	[...svg.querySelectorAll(".gpm-e")].forEach((el) => el.remove());
	const box = (id) => {
		const el = document.getElementById("gpm-" + id);
		if (!el) return null;
		const r = el.getBoundingClientRect();
		if (el.classList.contains("gpm-dwrap")) {
			const cx = r.left - g.left + r.width / 2, cy = r.top - g.top + r.height / 2, h = 76;
			return { l: cx - h, t: cy - h, w: 2 * h, h: 2 * h, r: cx + h, b: cy + h, cx, cy };
		}
		return { l: r.left - g.left, t: r.top - g.top, w: r.width, h: r.height, r: r.right - g.left, b: r.bottom - g.top,
			cx: r.left - g.left + r.width / 2, cy: r.top - g.top + r.height / 2 };
	};
	const NS = "http://www.w3.org/2000/svg";
	const path = (d, dashed) => {
		const p = document.createElementNS(NS, "path");
		p.setAttribute("class", "gpm-e"); p.setAttribute("d", d); p.setAttribute("fill", "none"); p.setAttribute("stroke", "#333"); p.setAttribute("stroke-width", "1.7");
		if (dashed) p.setAttribute("stroke-dasharray", "6 4");
		p.setAttribute("marker-end", "url(#gpm-arrow)");
		svg.appendChild(p);
	};
	const label = (x, y, text) => {
		const t = document.createElementNS(NS, "text");
		t.setAttribute("x", x); t.setAttribute("y", y); t.setAttribute("class", "gpm-label gpm-e"); t.textContent = text;
		svg.appendChild(t);
	};
	map.edges.forEach(([from, to, o]) => {
		const a = box(from), b = box(to);
		if (!a || !b) return;
		o = o || {};
		let d, lx, ly;
		const right = b.cx > a.cx;
		const sameRow = Math.abs(a.cy - b.cy) < 40;
		const sameCol = Math.abs(a.cx - b.cx) < 20;
		if (o.route === "back") {
			// loop back up the gutter to the right of the lane, entering the target from its right side
			const gx = Math.max(a.r, b.r) + 10;
			d = `M ${a.r} ${a.cy} H ${gx} V ${b.cy} H ${b.r}`;
		} else if (sameRow) {
			const fromx = right ? a.r : a.l, tox = right ? b.l : b.r;
			d = `M ${fromx} ${a.cy} H ${tox}`;
			lx = (fromx + tox) / 2 - 8; ly = a.cy - 7;
		} else if (o.route === "exit") {
			// leave a decision from its side corner, then drop into the target's top
			const fromx = right ? a.r : a.l;
			d = `M ${fromx} ${a.cy} H ${b.cx} V ${b.t}`;
			lx = fromx + (right ? 8 : -22); ly = a.cy - 7;
		} else if (o.route === "drop") {
			// straight down from the decision, then into the target's side
			d = `M ${a.cx} ${a.b} V ${b.cy} H ${right ? b.l : b.r}`;
			lx = a.cx + 8; ly = a.b + 16;
		} else if (sameCol) {
			d = `M ${a.cx} ${a.b} V ${b.t}`;
			lx = a.cx + 8; ly = a.b + 16;
		} else {
			const my = a.b + Math.max(12, (b.t - a.b) / 2);
			d = `M ${a.cx} ${a.b} V ${my} H ${b.cx} V ${b.t}`;
			lx = a.cx + 8; ly = a.b + 16;
		}
		path(d, o.dashed);
		if (o.label) label(lx, ly, __(o.label));
	});
};
