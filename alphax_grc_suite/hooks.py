app_name = "alphax_grc_suite"
app_title = "GRC Suite"
app_publisher = "Neotec Integrated Solutions"
app_description = "Governance, Risk, Compliance, Audit, Privacy, Third-Party and AI governance for your ERP"
app_email = "info@neotec.ai"
app_license = "Commercial"
required_apps = ["frappe", "erpnext"]  # AlphaX Trust is optional: when installed, the Suite feeds its Trust Center

add_to_apps_screen = [
	{
		"name": app_name,
		"logo": "/assets/alphax_grc_suite/images/grc.svg",
		"title": "GRC Suite",
		"route": "/app/grc-cockpit",
		"has_permission": "alphax_grc_suite.utils.permissions.has_app_permission",
	}
]

app_include_css = "/assets/alphax_grc_suite/css/alphax_grc.css"
app_include_js = ["/assets/alphax_grc_suite/js/alphax_grc_ai.js", "/assets/alphax_grc_suite/js/ai_suggestions.js", "/assets/alphax_grc_suite/js/axg_ui.js",
	"/assets/alphax_grc_suite/js/axg_demo.js"]

# Form scripts that extend Suite DocTypes with internal-audit actions
doctype_js = {
	"GRC Audit Plan": "public/js/ia/grc_audit_plan.js",
	"GRC Audit Engagement": "public/js/ia/grc_audit_engagement.js",
	"GRC Action": "public/js/ia/grc_action.js",
	"GRC Finding": "public/js/ia/grc_finding.js",
	"GRC Incident": "public/js/ia/grc_incident.js",
}

# Installation -------------------------------------------------------------
after_install = [
	"alphax_grc_suite.setup.install.after_install",
]
after_migrate = [
	"alphax_grc_suite.setup.install.after_migrate",
]
before_uninstall = "alphax_grc_suite.setup.install.before_uninstall"

# Document events -----------------------------------------------------------
doc_events = {
	"*": {"after_insert": "alphax_grc_suite.ai.automation.on_doc_event", "on_update": "alphax_grc_suite.ai.automation.on_doc_event"},
	"GRC Audit Procedure": {"on_update": "alphax_grc_suite.internal_audit.auto_observe.on_procedure_update"},
	"GRC Settings": {"on_change": "alphax_grc_suite.utils.brand.clear_cache"},
	"GRC Agent": {"on_update": "alphax_grc_suite.grc_ai_governance.doctype.grc_ai_agent_register.grc_ai_agent_register.sync_grc_agent"},
	"GRC Control": {
		"on_update": [
			"alphax_grc_suite.utils.scoring.propagate_control_effectiveness",
			"alphax_grc_suite.api.threat_intel.update_mitigation_controls",
		],
	},
	"GRC Vulnerability": {
		"before_validate": "alphax_grc_suite.api.threat_intel.enrich_vulnerability",
		"validate": "alphax_grc_suite.api.threat_intel.apply_kev_due",
	},
	"GRC Action": {
		"validate": "alphax_grc_suite.internal_audit.followup.on_action_validate",
		"on_update": "alphax_grc_suite.utils.scoring.refresh_action_parent",
		"on_trash": "alphax_grc_suite.utils.scoring.refresh_action_parent",
	},
	"GRC Finding": {
		"validate": "alphax_grc_suite.internal_audit.universe.on_finding_validate",
		"after_insert": "alphax_grc_suite.internal_audit.universe.on_finding_insert",
		"on_update": [
			"alphax_grc_suite.utils.scoring.refresh_finding_parent",
			"alphax_grc_suite.consulting.engagement_automation.on_finding_update",
		],
	},
	"GRC Audit Plan": {
		"validate": "alphax_grc_suite.internal_audit.planning.on_validate",
	},
	"GRC Audit Engagement": {
		"validate": "alphax_grc_suite.internal_audit.engagement.on_validate",
		"on_update": "alphax_grc_suite.internal_audit.engagement.on_update",
	},
	"GRC Incident": {
		"validate": "alphax_grc_suite.internal_audit.incidents.on_validate",
		"on_update": "alphax_grc_suite.internal_audit.incidents.on_update",
	},
	"GRC Check Run": {
		"after_insert": "alphax_grc_suite.internal_audit.monitoring.on_check_run",
	},
	"User": {
		"after_insert": "alphax_grc_suite.utils.acks.on_new_user",
	},
	"Employee": {
		"on_update": "alphax_grc_suite.utils.acks.on_new_user",
	},
	"GRC Evidence": {
		"on_update": "alphax_grc_suite.api.evidence_review.queue_pre_review",
	},
	"GRC Aramco Incident Notification": {"on_update": "alphax_grc_suite.consulting.alerts.aramco_incident_on_update"},
	"GRC Evidence Rule": {"on_update": "alphax_grc_suite.consulting.alerts.clear_rule_cache",
		"on_trash": "alphax_grc_suite.consulting.alerts.clear_rule_cache"},
}

# Evidence rules marked "evaluate when the source record is saved": added next to any existing hooks on these DocTypes.
# Costs one cache read per save unless an active real-time rule targets the DocType.
for _dt in ("Employee", "Employee Separation", "Sales Invoice", "Purchase Invoice", "Journal Entry", "Payment Entry",
		"Purchase Order", "Asset", "Supplier", "Customer", "User", "User Permission", "Stock Entry", "Issue"):
	_ev = doc_events.setdefault(_dt, {})
	_cur = _ev.get("on_update")
	_ev["on_update"] = ([_cur] if isinstance(_cur, str) else list(_cur or [])) + ["alphax_grc_suite.consulting.alerts.on_record_save"]
del _dt, _ev, _cur

# Scheduler ----------------------------------------------------------------
scheduler_events = {
	"hourly": [
		"alphax_grc_suite.connectors.engine.hourly",
		"alphax_grc_suite.agents.engine.hourly",
		"alphax_grc_suite.grc_setup.doctype.grc_insight_post.grc_insight_post.publish_scheduled",
		"alphax_grc_suite.monitoring.runner.run_hourly",
		"alphax_grc_suite.tasks.incident_deadlines",
	],
	"daily": [
		"alphax_grc_suite.sso.saml.purge_assertions",
		"alphax_grc_suite.connectors.engine.daily",
		"alphax_grc_suite.agents.engine.daily",
		"alphax_grc_suite.compliance_scanner.daily",
		"alphax_grc_suite.grc_privacy.doctype.grc_consent_record.grc_consent_record.expire",
		"alphax_grc_suite.grc_ai_governance.doctype.grc_ai_agent_register.grc_ai_agent_register.flag_reviews",
		"alphax_grc_suite.grc_compliance.doctype.grc_compliance_requirement.grc_compliance_requirement.daily",
		"alphax_grc_suite.monitoring.runner.run_daily",
		"alphax_grc_suite.tasks.daily_housekeeping",
		"alphax_grc_suite.tasks.daily_reminders",
		"alphax_grc_suite.tasks.escalate_overdue",
		"alphax_grc_suite.tasks.expire_exceptions_and_acceptances",
		"alphax_grc_suite.tasks.obligation_reminders",
		"alphax_grc_suite.tasks.posture_snapshot",
		"alphax_grc_suite.utils.acks.daily",
		"alphax_grc_suite.grc_governance.doctype.grc_training_record.grc_training_record.daily",
		"alphax_grc_suite.grc_risk.doctype.grc_risk.grc_risk.daily",
		"alphax_grc_suite.grc_risk.doctype.grc_kri.grc_kri.daily",
		"alphax_grc_suite.grc_risk.doctype.grc_emerging_risk.grc_emerging_risk.daily",
		"alphax_grc_suite.internal_audit.tasks.daily",
		"alphax_grc_suite.internal_audit.analytics.daily",
		"alphax_grc_suite.grc_automation.doctype.grc_evidence_rule.grc_evidence_rule.evaluate_all_active_rules",
		"alphax_grc_suite.consulting.alerts.daily",
		"alphax_grc_suite.ai.automation.daily",
		"alphax_grc_suite.grc_third_party.doctype.grc_third_party_contract.grc_third_party_contract.daily_status_refresh",
	],
	"weekly": [
		"alphax_grc_suite.privacy_discovery.weekly",
		"alphax_grc_suite.connectors.engine.weekly",
		"alphax_grc_suite.agents.engine.weekly",
		"alphax_grc_suite.monitoring.runner.run_weekly",
		"alphax_grc_suite.tasks.weekly_digest",
		"alphax_grc_suite.internal_audit.analytics.weekly",
		"alphax_grc_suite.api.quality.weekly_digest",
		"alphax_grc_suite.api.threat_intel.weekly_sync",
		"alphax_grc_suite.ai.automation.weekly",
	],
	"monthly": [
		"alphax_grc_suite.monitoring.runner.run_monthly",
		"alphax_grc_suite.internal_audit.analytics.monthly",
	],
}

# AlphaX Trust: live readiness, control areas, policies and sub-processors on the Trust Center,
# and the AlphaX Trust app tile for GRC users
alphax_trust_providers = ["alphax_grc_suite.integrations.trust.provide"]
alphax_trust_app_roles = ["GRC Manager", "GRC Analyst"]

# Global search -------------------------------------------------------------
global_search_doctypes = {
	"Default": [
		{"doctype": "GRC Risk", "index": 0},
		{"doctype": "GRC Control", "index": 1},
		{"doctype": "GRC Requirement", "index": 2},
		{"doctype": "GRC Policy", "index": 3},
		{"doctype": "GRC Finding", "index": 4},
		{"doctype": "GRC Asset", "index": 5},
		{"doctype": "GRC Auditable Entity", "index": 6},
		{"doctype": "GRC Audit Engagement", "index": 7},
		{"doctype": "GRC Audit Report", "index": 8},
	]
}

# Fixtures: roles only (master data is seeded idempotently in after_migrate)
fixtures = []

export_python_type_annotations = False

# Row-level access: staff see only their own policy acknowledgements
permission_query_conditions = {
	"GRC Board": "alphax_grc_suite.grc_governance.doctype.grc_board.grc_board.board_query",
	"GRC Board Meeting": "alphax_grc_suite.grc_governance.doctype.grc_board.grc_board.meeting_query",
	"GRC Board Resolution": "alphax_grc_suite.grc_governance.doctype.grc_board.grc_board.resolution_query",
	"GRC Self Assessment Response": "alphax_grc_suite.grc_internal_audit.doctype.grc_self_assessment_response.grc_self_assessment_response.get_permission_query_conditions",
	"GRC Policy Acknowledgement": "alphax_grc_suite.grc_governance.doctype.grc_policy_acknowledgement.grc_policy_acknowledgement.get_permission_query_conditions",
	"GRC Training Record": "alphax_grc_suite.grc_governance.doctype.grc_training_record.grc_training_record.get_permission_query_conditions",
}
has_permission = {
	"GRC Board": "alphax_grc_suite.grc_governance.doctype.grc_board.grc_board.has_board_permission",
	"GRC Board Meeting": "alphax_grc_suite.grc_governance.doctype.grc_board.grc_board.has_board_permission",
	"GRC Board Resolution": "alphax_grc_suite.grc_governance.doctype.grc_board.grc_board.has_board_permission",
	"GRC Self Assessment Response": "alphax_grc_suite.grc_internal_audit.doctype.grc_self_assessment_response.grc_self_assessment_response.has_permission",
	"GRC Policy Acknowledgement": "alphax_grc_suite.grc_governance.doctype.grc_policy_acknowledgement.grc_policy_acknowledgement.has_permission",
	"GRC Training Record": "alphax_grc_suite.grc_governance.doctype.grc_training_record.grc_training_record.has_permission",
}

website_redirects = [{"source": "/alphax-grc", "target": "/grc"}]

jinja = {"methods": ["alphax_grc_suite.utils.brand.brand"]}

boot_session = ["alphax_grc_suite.utils.brand.boot_session", "alphax_grc_suite.ai.automation.boot_session"]

website_route_rules = [{"from_route": "/grc-insights/<slug>", "to_route": "grc-insights-post"}]

# Neotec AI (optional, when installed on the same site): connected app and coworker tools
neotec_ai_integrations = ["alphax_grc_suite.integrations.neotec_ai.spec"]
neotec_ai_tools = ["alphax_grc_suite.integrations.neotec_ai.coworker_tools"]
