app_name = "alphax_grc_suite"
app_title = "AlphaX GRC Suite"
app_publisher = "Neotec Integrated Solutions"
app_description = "Governance, Risk, Compliance, Audit, Privacy, Third-Party and AI governance for ERPNext"
app_email = "info@neotec.ai"
app_license = "Commercial"
required_apps = ["frappe", "erpnext", "alphax_trust"]

add_to_apps_screen = [
	{
		"name": app_name,
		"logo": "/assets/alphax_grc_suite/images/alphax-grc.svg",
		"title": "AlphaX GRC",
		"route": "/app/grc-cockpit",
		"has_permission": "alphax_grc_suite.utils.permissions.has_app_permission",
	}
]

app_include_css = "/assets/alphax_grc_suite/css/alphax_grc.css"

# Installation -------------------------------------------------------------
after_install = "alphax_grc_suite.setup.install.after_install"
after_migrate = "alphax_grc_suite.setup.install.after_migrate"
before_uninstall = "alphax_grc_suite.setup.install.before_uninstall"

# Document events -----------------------------------------------------------
doc_events = {
	"GRC Control": {
		"on_update": "alphax_grc_suite.utils.scoring.propagate_control_effectiveness",
	},
	"GRC Action": {
		"on_update": "alphax_grc_suite.utils.scoring.refresh_action_parent",
		"on_trash": "alphax_grc_suite.utils.scoring.refresh_action_parent",
	},
	"GRC Finding": {
		"on_update": "alphax_grc_suite.utils.scoring.refresh_finding_parent",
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
}

# Scheduler ----------------------------------------------------------------
scheduler_events = {
	"hourly": [
		"alphax_grc_suite.monitoring.runner.run_hourly",
		"alphax_grc_suite.tasks.incident_deadlines",
	],
	"daily": [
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
	],
	"weekly": [
		"alphax_grc_suite.monitoring.runner.run_weekly",
		"alphax_grc_suite.tasks.weekly_digest",
	],
	"monthly": [
		"alphax_grc_suite.monitoring.runner.run_monthly",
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
	]
}

# Fixtures: roles only (master data is seeded idempotently in after_migrate)
fixtures = []

export_python_type_annotations = False

# Row-level access: staff see only their own policy acknowledgements
permission_query_conditions = {
	"GRC Policy Acknowledgement": "alphax_grc_suite.grc_governance.doctype.grc_policy_acknowledgement.grc_policy_acknowledgement.get_permission_query_conditions",
	"GRC Training Record": "alphax_grc_suite.grc_governance.doctype.grc_training_record.grc_training_record.get_permission_query_conditions",
}
has_permission = {
	"GRC Policy Acknowledgement": "alphax_grc_suite.grc_governance.doctype.grc_policy_acknowledgement.grc_policy_acknowledgement.has_permission",
	"GRC Training Record": "alphax_grc_suite.grc_governance.doctype.grc_training_record.grc_training_record.has_permission",
}
