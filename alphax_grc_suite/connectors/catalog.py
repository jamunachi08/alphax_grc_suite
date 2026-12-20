# Copyright (c) 2026, Neotec Integrated Solutions
"""Evidence connector catalogue. Each connector names its authentication and a list of checks; each check names one
API request, a rule over the response and its control references. Results are posted through the evidence ingest
pipeline with SCF references, which resolve to AlphaX controls; NCA ECC and ISO references are shown on findings.

Rule kinds:
  each       every item (after `where`) must satisfy `test`; failing items are violations
  count_max  at most `max` items may match `where`
  count_min  at least `min` items must match `where`
  object     the response object (or its first item) must satisfy `test`
Predicates: {"field", "op", "value"} with ops eq, ne, in, nin, true, false, exists, gte, lte, older_days,
newer_days, contains, not_contains, len_lte, ratio_gte (with "den"); {"all": [...]} and {"any": [...]} combine them.
Placeholders in paths, hosts and bodies come from the connector: {tenant}, {region} and any key of its extra settings.
"""

MS_TOKEN = "https://login.microsoftonline.com/{tenant}/oauth2/v2.0/token"


def T(code, title, scf, refs, severity, request, rule, resource=None):
	return {"code": code, "title": title, "scf": scf, "refs": refs, "severity": severity, "request": request, "rule": rule,
		"resource": resource}


def P(field, op, value=None, **kw):
	return dict(field=field, op=op, value=value, **kw)


CATALOG = {
	"entra_id": {"title": "Microsoft Entra ID", "auth": "oauth2", "base_url": "https://graph.microsoft.com/v1.0",
		"token_url": MS_TOKEN, "scope": "https://graph.microsoft.com/.default", "needs": ["tenant", "client_id", "client_secret"],
		"help": "App registration with Graph application permissions: User.Read.All, AuditLog.Read.All, RoleManagement.Read.Directory, Policy.Read.All, UserAuthenticationMethod.Read.All.",
		"tests": [
			T("ENTRA-MFA", "Every member is registered for MFA", "IAC-06", "NCA ECC 2-2-3; ISO 27001 A.8.5", "High",
				{"path": "/reports/authenticationMethods/userRegistrationDetails", "items": "value"},
				{"kind": "each", "where": P("userType", "eq", "member"), "test": P("isMfaRegistered", "true")}, "userPrincipalName"),
			T("ENTRA-STALE", "No enabled account unused for 90 days", "IAC-15", "NCA ECC 2-2-3; ISO 27001 A.5.18", "Medium",
				{"path": "/users", "params": {"$select": "userPrincipalName,accountEnabled,signInActivity", "$top": "999"}, "items": "value"},
				{"kind": "each", "where": P("accountEnabled", "true"), "test": P("signInActivity.lastSignInDateTime", "newer_days", 90)}, "userPrincipalName"),
			T("ENTRA-GA", "At most 4 Global Administrators", "IAC-16", "NCA ECC 2-2-3; ISO 27001 A.8.2", "High",
				{"path": "/directoryRoles(roleTemplateId='62e90394-69f5-4237-9190-012177145e10')/members", "items": "value"},
				{"kind": "count_max", "max": 4}, "userPrincipalName"),
			T("ENTRA-CA", "Conditional Access policies are enabled", "IAC-06", "NCA ECC 2-2-3; ISO 27001 A.8.5", "High",
				{"path": "/identity/conditionalAccess/policies", "items": "value"},
				{"kind": "count_min", "min": 1, "where": P("state", "eq", "enabled")}, "displayName"),
		]},
	"microsoft_365": {"title": "Microsoft 365 and Intune", "auth": "oauth2", "base_url": "https://graph.microsoft.com/v1.0",
		"token_url": MS_TOKEN, "scope": "https://graph.microsoft.com/.default", "needs": ["tenant", "client_id", "client_secret"],
		"help": "Graph application permissions: SecurityEvents.Read.All, DeviceManagementManagedDevices.Read.All.",
		"tests": [
			T("M365-SCORE", "Microsoft Secure Score is at least 60%", "CFG-02", "NCA ECC 2-3-1; ISO 27001 A.8.9", "Medium",
				{"path": "/security/secureScores", "params": {"$top": "1"}, "items": "value"},
				{"kind": "object", "test": P("currentScore", "ratio_gte", 0.6, den="maxScore")}),
			T("M365-COMPLIANT", "Managed devices are compliant", "END-04", "NCA ECC 2-3-1; ISO 27001 A.8.1", "Medium",
				{"path": "/deviceManagement/managedDevices", "params": {"$select": "deviceName,complianceState"}, "items": "value"},
				{"kind": "each", "test": P("complianceState", "eq", "compliant")}, "deviceName"),
			T("M365-ENCRYPT", "Managed devices are encrypted", "CRY-05", "NCA ECC 2-8-3; ISO 27001 A.8.24", "High",
				{"path": "/deviceManagement/managedDevices", "params": {"$select": "deviceName,isEncrypted"}, "items": "value"},
				{"kind": "each", "test": P("isEncrypted", "true")}, "deviceName"),
		]},
	"defender_endpoint": {"title": "Microsoft Defender for Endpoint", "auth": "oauth2", "base_url": "https://api.securitycenter.microsoft.com",
		"token_url": MS_TOKEN, "scope": "https://api.securitycenter.microsoft.com/.default", "needs": ["tenant", "client_id", "client_secret"],
		"help": "WindowsDefenderATP application permissions: Machine.Read.All, Score.Read.All.",
		"tests": [
			T("MDE-EXPOSURE", "Exposure score is 30 or lower", "VPM-01", "NCA ECC 2-10-3; ISO 27001 A.8.8", "Medium",
				{"path": "/api/exposureScore"}, {"kind": "object", "test": P("score", "lte", 30)}),
			T("MDE-HEALTH", "Onboarded devices report healthy", "END-04", "NCA ECC 2-3-1; ISO 27001 A.8.7", "Medium",
				{"path": "/api/machines", "items": "value"},
				{"kind": "each", "where": P("onboardingStatus", "eq", "Onboarded"), "test": P("healthStatus", "eq", "Active")}, "computerDnsName"),
		]},
	"azure": {"title": "Microsoft Azure", "auth": "oauth2", "base_url": "https://management.azure.com",
		"token_url": MS_TOKEN, "scope": "https://management.azure.com/.default", "needs": ["tenant", "client_id", "client_secret", "subscription"],
		"help": "Service principal with the Reader and Security Reader roles on the subscription. Extra settings: {\"subscription\": \"<id>\"}.",
		"tests": [
			T("AZ-SCORE", "Defender for Cloud secure score is at least 60%", "CFG-02", "NCA ECC 2-3-1; NCA CCC 2-3", "Medium",
				{"path": "/subscriptions/{subscription}/providers/Microsoft.Security/secureScores", "params": {"api-version": "2020-01-01"}, "items": "value"},
				{"kind": "each", "test": P("properties.score.percentage", "gte", 0.6)}, "name"),
			T("AZ-HTTPS", "Storage accounts accept HTTPS only", "CRY-03", "NCA ECC 2-8-3; ISO 27001 A.8.24", "High",
				{"path": "/subscriptions/{subscription}/providers/Microsoft.Storage/storageAccounts", "params": {"api-version": "2023-01-01"}, "items": "value"},
				{"kind": "each", "test": P("properties.supportsHttpsTrafficOnly", "true")}, "name"),
			T("AZ-TLS", "Storage accounts require TLS 1.2", "CRY-03", "NCA ECC 2-8-3; ISO 27001 A.8.24", "Medium",
				{"path": "/subscriptions/{subscription}/providers/Microsoft.Storage/storageAccounts", "params": {"api-version": "2023-01-01"}, "items": "value"},
				{"kind": "each", "test": P("properties.minimumTlsVersion", "eq", "TLS1_2")}, "name"),
			T("AZ-KV", "Key vaults have purge protection", "CRY-09", "NCA ECC 2-8-3; ISO 27001 A.8.24", "Medium",
				{"path": "/subscriptions/{subscription}/providers/Microsoft.KeyVault/vaults", "params": {"api-version": "2023-07-01"}, "items": "value"},
				{"kind": "each", "test": P("properties.enablePurgeProtection", "true")}, "name"),
		]},
	"sentinel": {"title": "Microsoft Sentinel", "auth": "oauth2", "base_url": "https://management.azure.com",
		"token_url": MS_TOKEN, "scope": "https://management.azure.com/.default",
		"needs": ["tenant", "client_id", "client_secret", "subscription", "resource_group", "workspace"],
		"help": "Microsoft Sentinel Reader role. Extra settings: subscription, resource_group, workspace.",
		"tests": [
			T("SENT-AGE", "No high-severity incident open for more than 7 days", "IRO-02", "NCA ECC 2-13-3; ISO 27001 A.5.26", "High",
				{"path": "/subscriptions/{subscription}/resourceGroups/{resource_group}/providers/Microsoft.OperationalInsights/workspaces/{workspace}/providers/Microsoft.SecurityInsights/incidents",
					"params": {"api-version": "2023-02-01"}, "items": "value"},
				{"kind": "count_max", "max": 0, "where": {"all": [P("properties.status", "ne", "Closed"), P("properties.severity", "eq", "High"),
					P("properties.createdTimeUtc", "older_days", 7)]}}, "properties.title"),
		]},
	"okta": {"title": "Okta", "auth": "header", "header": "Authorization", "header_format": "SSWS {token}", "base_url": "https://{tenant}",
		"needs": ["tenant", "api_token"], "help": "Read-only administrator API token. Tenant: your Okta domain, e.g. company.okta.com.",
		"tests": [
			T("OKTA-PWD", "Password policies require at least 12 characters", "IAC-10", "NCA ECC 2-2-3; ISO 27001 A.5.17", "Medium",
				{"path": "/api/v1/policies", "params": {"type": "PASSWORD"}},
				{"kind": "each", "test": P("settings.password.complexity.minLength", "gte", 12)}, "name"),
			T("OKTA-STALE", "No active user unused for 90 days", "IAC-15", "NCA ECC 2-2-3; ISO 27001 A.5.18", "Medium",
				{"path": "/api/v1/users", "params": {"filter": "status eq \"ACTIVE\"", "limit": "200"}},
				{"kind": "each", "test": P("lastLogin", "newer_days", 90)}, "profile.login"),
		]},
	"google_workspace": {"title": "Google Workspace", "auth": "google", "base_url": "https://admin.googleapis.com",
		"scope": "https://www.googleapis.com/auth/admin.directory.user.readonly", "needs": ["client_secret", "username"],
		"help": "Service account key (JSON) in Client Secret, with domain-wide delegation; Username: a super admin to act as.",
		"tests": [
			T("GWS-2SV", "Active users are enrolled in 2-step verification", "IAC-06", "NCA ECC 2-2-3; ISO 27001 A.8.5", "High",
				{"path": "/admin/directory/v1/users", "params": {"customer": "my_customer", "maxResults": "500"}, "items": "users"},
				{"kind": "each", "where": P("suspended", "false"), "test": P("isEnrolledIn2Sv", "true")}, "primaryEmail"),
			T("GWS-ADMINS", "At most 4 super administrators", "IAC-16", "NCA ECC 2-2-3; ISO 27001 A.8.2", "High",
				{"path": "/admin/directory/v1/users", "params": {"customer": "my_customer", "maxResults": "500"}, "items": "users"},
				{"kind": "count_max", "max": 4, "where": P("isAdmin", "true")}, "primaryEmail"),
		]},
	"google_cloud": {"title": "Google Cloud", "auth": "google", "base_url": "https://cloudresourcemanager.googleapis.com",
		"scope": "https://www.googleapis.com/auth/cloud-platform", "needs": ["client_secret", "project"],
		"help": "Service account key (JSON) in Client Secret with the Security Reviewer role. Extra settings: {\"project\": \"<id>\"}.",
		"tests": [
			T("GCP-AUDIT", "Audit logging is configured", "MON-02", "NCA ECC 2-12-3; ISO 27001 A.8.15", "Medium",
				{"path": "/v1/projects/{project}:getIamPolicy", "method": "POST", "json": {"options": {"requestedPolicyVersion": 3}}, "items": "auditConfigs"},
				{"kind": "count_min", "min": 1}, "service"),
			T("GCP-PUBLIC", "No IAM role is granted to the public", "IAC-08", "NCA ECC 2-2-3; ISO 27001 A.5.15", "High",
				{"path": "/v1/projects/{project}:getIamPolicy", "method": "POST", "json": {"options": {"requestedPolicyVersion": 3}}, "items": "bindings"},
				{"kind": "each", "test": {"all": [P("members", "not_contains", "allUsers"), P("members", "not_contains", "allAuthenticatedUsers")]}}, "role"),
		]},
	"aws": {"title": "Amazon Web Services", "auth": "aws", "needs": ["client_id", "client_secret", "region"],
		"help": "Access key of a read-only IAM user or role (SecurityAudit policy). Client ID: access key ID; Client Secret: secret key.",
		"tests": [
			T("AWS-ROOT-MFA", "Root account has MFA", "IAC-06", "NCA ECC 2-2-3; ISO 27001 A.8.5", "Critical",
				{"aws": {"service": "iam", "region": "us-east-1", "host": "iam.amazonaws.com", "method": "GET",
					"query": {"Action": "GetAccountSummary", "Version": "2010-05-08"}, "format": "xml"}, "items": "GetAccountSummaryResult.SummaryMap.entry"},
				{"kind": "count_min", "min": 1, "where": {"all": [P("key", "eq", "AccountMFAEnabled"), P("value", "eq", "1")]}}),
			T("AWS-PWD", "Password policy requires at least 14 characters", "IAC-10", "NCA ECC 2-2-3; ISO 27001 A.5.17", "Medium",
				{"aws": {"service": "iam", "region": "us-east-1", "host": "iam.amazonaws.com", "method": "GET",
					"query": {"Action": "GetAccountPasswordPolicy", "Version": "2010-05-08"}, "format": "xml"}, "items": "GetAccountPasswordPolicyResult.PasswordPolicy"},
				{"kind": "object", "test": P("MinimumPasswordLength", "gte", 14)}),
			T("AWS-TRAIL", "A multi-region CloudTrail is logging", "MON-02", "NCA ECC 2-12-3; ISO 27001 A.8.15", "High",
				{"aws": {"service": "cloudtrail", "host": "cloudtrail.{region}.amazonaws.com", "method": "POST",
					"target": "com.amazonaws.cloudtrail.v20131101.CloudTrail_20131101.DescribeTrails", "json": {}}, "items": "trailList"},
				{"kind": "count_min", "min": 1, "where": P("IsMultiRegionTrail", "true")}, "Name"),
			T("AWS-GUARDDUTY", "GuardDuty is enabled", "MON-01", "NCA ECC 2-12-3; ISO 27001 A.8.16", "High",
				{"aws": {"service": "guardduty", "host": "guardduty.{region}.amazonaws.com", "method": "GET", "path": "/detector"}, "items": "detectorIds"},
				{"kind": "count_min", "min": 1}),
			T("AWS-SECHUB", "No new critical Security Hub finding", "VPM-01", "NCA ECC 2-10-3; ISO 27001 A.8.8", "High",
				{"aws": {"service": "securityhub", "host": "securityhub.{region}.amazonaws.com", "method": "POST", "path": "/findings",
					"json": {"Filters": {"SeverityLabel": [{"Value": "CRITICAL", "Comparison": "EQUALS"}], "RecordState": [{"Value": "ACTIVE", "Comparison": "EQUALS"}],
						"WorkflowStatus": [{"Value": "NEW", "Comparison": "EQUALS"}]}, "MaxResults": 100}}, "items": "Findings"},
				{"kind": "count_max", "max": 0}, "Title"),
		]},
	"active_directory": {"title": "Active Directory (LDAP)", "auth": "ldap", "needs": ["tenant", "username", "client_secret", "base_dn"],
		"help": "Tenant: ldaps://server:636. Username: bind DN of a read-only account; Client Secret: its password. Extra settings: {\"base_dn\": \"DC=company,DC=local\"}.",
		"tests": [
			T("AD-NOEXPIRE", "No enabled user has a non-expiring password", "IAC-10", "NCA ECC 2-2-3; ISO 27001 A.5.17", "Medium",
				{"ldap": {"filter": "(&(objectCategory=person)(objectClass=user)(userAccountControl:1.2.840.113556.1.4.803:=65536)(!(userAccountControl:1.2.840.113556.1.4.803:=2)))",
					"attributes": ["sAMAccountName"]}}, {"kind": "count_max", "max": 0}, "sAMAccountName"),
			T("AD-STALE", "No enabled account unused for 90 days", "IAC-15", "NCA ECC 2-2-3; ISO 27001 A.5.18", "Medium",
				{"ldap": {"filter": "(&(objectCategory=person)(objectClass=user)(!(userAccountControl:1.2.840.113556.1.4.803:=2)))",
					"attributes": ["sAMAccountName", "lastLogonTimestamp"]}},
				{"kind": "each", "test": P("lastLogonTimestamp", "newer_days", 90)}, "sAMAccountName"),
			T("AD-DA", "At most 5 Domain Admins", "IAC-16", "NCA ECC 2-2-3; ISO 27001 A.8.2", "High",
				{"ldap": {"filter": "(&(objectClass=group)(cn=Domain Admins))", "attributes": ["member"]}},
				{"kind": "object", "test": P("member", "len_lte", 5)}),
		]},
	"cloudflare": {"title": "Cloudflare", "auth": "bearer", "base_url": "https://api.cloudflare.com/client/v4", "needs": ["api_token"],
		"help": "API token with Zone Settings Read on all zones.",
		"tests": [
			T("CF-TLS", "Zones require TLS 1.2 or higher", "CRY-03", "NCA ECC 2-8-3; ISO 27001 A.8.24", "Medium",
				{"path": "/zones", "params": {"per_page": "50"}, "items": "result",
					"each_request": {"path": "/zones/{id}/settings/min_tls_version", "as": "min_tls", "items": "result"}},
				{"kind": "each", "test": P("min_tls.value", "in", ["1.2", "1.3"])}, "name"),
			T("CF-HTTPS", "Zones always redirect to HTTPS", "CRY-03", "NCA ECC 2-8-3; ISO 27001 A.8.24", "Medium",
				{"path": "/zones", "params": {"per_page": "50"}, "items": "result",
					"each_request": {"path": "/zones/{id}/settings/always_use_https", "as": "https", "items": "result"}},
				{"kind": "each", "test": P("https.value", "eq", "on")}, "name"),
		]},
	"github": {"title": "GitHub", "auth": "bearer", "base_url": "https://api.github.com", "needs": ["api_token", "org"],
		"headers": {"Accept": "application/vnd.github+json"},
		"help": "Fine-grained token with read access to organisation administration and security alerts. Extra settings: {\"org\": \"<name>\"}.",
		"tests": [
			T("GH-2FA", "Organisation requires two-factor authentication", "IAC-06", "NCA ECC 2-2-3; ISO 27001 A.8.5", "High",
				{"path": "/orgs/{org}"}, {"kind": "object", "test": P("two_factor_requirement_enabled", "true")}),
			T("GH-DEPENDABOT", "No open critical Dependabot alert", "VPM-01", "NCA ECC 2-10-3; ISO 27001 A.8.8", "High",
				{"path": "/orgs/{org}/dependabot/alerts", "params": {"state": "open", "severity": "critical", "per_page": "100"}},
				{"kind": "count_max", "max": 0}, "repository.full_name"),
			T("GH-SECRETS", "Secret scanning is on for active repositories", "TDA-02", "NCA ECC 2-15-3; ISO 27001 A.8.28", "Medium",
				{"path": "/orgs/{org}/repos", "params": {"per_page": "100"}},
				{"kind": "each", "where": P("archived", "false"), "test": P("security_and_analysis.secret_scanning.status", "eq", "enabled")}, "full_name"),
		]},
	"gitlab": {"title": "GitLab", "auth": "header", "header": "PRIVATE-TOKEN", "header_format": "{token}", "base_url": "https://gitlab.com/api/v4",
		"needs": ["api_token", "group"], "help": "Personal or group access token with read_api. Extra settings: {\"group\": \"<id or path>\"}. Change Base URL for self-managed GitLab.",
		"tests": [
			T("GL-2FA", "Group requires two-factor authentication", "IAC-06", "NCA ECC 2-2-3; ISO 27001 A.8.5", "High",
				{"path": "/groups/{group}"}, {"kind": "object", "test": P("require_two_factor_authentication", "true")}),
		]},
	"jira": {"title": "Jira", "auth": "basic_token", "base_url": "https://{tenant}.atlassian.net", "needs": ["tenant", "username", "api_token"],
		"help": "Username: the account email; API Token: an Atlassian API token. Extra settings may set \"jql\".",
		"tests": [
			T("JIRA-OVERDUE", "No overdue security issue", "VPM-02", "NCA ECC 2-10-3; ISO 27001 A.8.8", "Medium",
				{"path": "/rest/api/3/search", "params": {"jql": "{jql}", "maxResults": "100", "fields": "summary"}, "items": "issues"},
				{"kind": "count_max", "max": 0}, "key"),
		], "defaults": {"jql": "labels = security AND statusCategory != Done AND duedate < now()"}},
	"servicenow": {"title": "ServiceNow ITSM", "auth": "basic", "base_url": "https://{tenant}.service-now.com", "needs": ["tenant", "username", "client_secret"],
		"help": "A read-only integration user. Client Secret: its password.",
		"tests": [
			T("SN-CHANGE", "No change implemented without approval", "CHG-02", "NCA ECC 2-3-3; ISO 27001 A.8.32", "High",
				{"path": "/api/now/table/change_request", "params": {"sysparm_query": "state=3^approval!=approved", "sysparm_fields": "number,short_description", "sysparm_limit": "100"}, "items": "result"},
				{"kind": "count_max", "max": 0}, "number"),
			T("SN-P1", "No P1 incident open for more than 30 days", "IRO-02", "NCA ECC 2-13-3; ISO 27001 A.5.26", "Medium",
				{"path": "/api/now/table/incident", "params": {"sysparm_query": "priority=1^active=true^opened_at<javascript:gs.daysAgoStart(30)", "sysparm_fields": "number,short_description", "sysparm_limit": "100"}, "items": "result"},
				{"kind": "count_max", "max": 0}, "number"),
		]},
	"crowdstrike": {"title": "CrowdStrike Falcon", "auth": "oauth2", "base_url": "https://api.crowdstrike.com", "token_url": "{base_url}/oauth2/token",
		"needs": ["client_id", "client_secret"], "help": "API client with Hosts: Read and Vulnerabilities: Read. Change Base URL for EU or US-2 clouds.",
		"tests": [
			T("CS-RFM", "No sensor in reduced functionality mode", "END-04", "NCA ECC 2-3-1; ISO 27001 A.8.7", "High",
				{"path": "/devices/queries/devices/v1", "params": {"filter": "reduced_functionality_mode:'yes'", "limit": "500"}, "items": "resources"},
				{"kind": "count_max", "max": 0}),
			T("CS-VULN", "No open critical vulnerability", "VPM-01", "NCA ECC 2-10-3; ISO 27001 A.8.8", "High",
				{"path": "/spotlight/queries/vulnerabilities/v1", "params": {"filter": "status:'open'+cve.severity:'CRITICAL'", "limit": "400"}, "items": "resources"},
				{"kind": "count_max", "max": 0}),
		]},
	"sentinelone": {"title": "SentinelOne", "auth": "header", "header": "Authorization", "header_format": "ApiToken {token}", "base_url": "https://{tenant}",
		"needs": ["tenant", "api_token"], "help": "Tenant: your management console host. API Token: a read-only service user token.",
		"tests": [
			T("S1-INFECTED", "No infected endpoint", "END-04", "NCA ECC 2-3-1; ISO 27001 A.8.7", "High",
				{"path": "/web/api/v2.1/agents", "params": {"infected": "true", "limit": "200"}, "items": "data"}, {"kind": "count_max", "max": 0}, "computerName"),
			T("S1-OUTDATED", "Agents are up to date", "END-04", "NCA ECC 2-3-1; ISO 27001 A.8.7", "Medium",
				{"path": "/web/api/v2.1/agents", "params": {"isUpToDate": "false", "limit": "200"}, "items": "data"}, {"kind": "count_max", "max": 0}, "computerName"),
		]},
	"tenable": {"title": "Tenable Vulnerability Management", "auth": "header", "header": "X-ApiKeys",
		"header_format": "accessKey={client_id};secretKey={secret}", "base_url": "https://cloud.tenable.com", "needs": ["client_id", "client_secret"],
		"help": "Client ID: access key; Client Secret: secret key of a read-only user.",
		"tests": [
			T("TEN-CRIT", "No critical vulnerability", "VPM-01", "NCA ECC 2-10-3; ISO 27001 A.8.8", "High",
				{"path": "/workbenches/vulnerabilities", "params": {"filter.0.filter": "severity", "filter.0.quality": "eq", "filter.0.value": "Critical"}, "items": "vulnerabilities"},
				{"kind": "count_max", "max": 0}, "plugin_name"),
		]},
	"fortigate": {"title": "Fortinet FortiGate", "auth": "bearer", "base_url": "https://{tenant}", "needs": ["tenant", "api_token"],
		"help": "Tenant: firewall host and port. API Token: a REST API administrator with read-only profile.",
		"tests": [
			T("FG-2FA", "Administrators use two-factor authentication", "IAC-06", "NCA ECC 2-2-3; ISO 27001 A.8.5", "High",
				{"path": "/api/v2/cmdb/system/admin", "items": "results"}, {"kind": "each", "test": P("two-factor", "ne", "disable")}, "name"),
			T("FG-TRUST", "Administrator access is limited to trusted hosts", "NET-04", "NCA ECC 2-5-3; ISO 27001 A.8.20", "Medium",
				{"path": "/api/v2/cmdb/system/admin", "items": "results"}, {"kind": "each", "test": P("trusthost1", "ne", "0.0.0.0 0.0.0.0")}, "name"),
		]},
	"knowbe4": {"title": "KnowBe4 security awareness", "auth": "bearer", "base_url": "https://us.api.knowbe4.com/v1", "needs": ["api_token"],
		"help": "Reporting API token. Change Base URL to the eu, ca, uk or de host if your account is there.",
		"tests": [
			T("KB4-TRAINING", "Training campaigns are at least 90% complete", "SAT-02", "NCA ECC 1-10-3; ISO 27001 A.6.3", "Medium",
				{"path": "/training/campaigns"}, {"kind": "each", "where": P("status", "ne", "Closed"), "test": P("completion_percentage", "gte", 90)}, "name"),
		]},
	"jamf": {"title": "Jamf Pro", "auth": "oauth2", "base_url": "https://{tenant}", "token_url": "{base_url}/api/oauth/token", "needs": ["tenant", "client_id", "client_secret"],
		"help": "API client with Read Computer Inventory Collection.",
		"tests": [
			T("JAMF-FV", "Mac startup disks are encrypted", "CRY-05", "NCA ECC 2-8-3; ISO 27001 A.8.24", "High",
				{"path": "/api/v1/computers-inventory", "params": {"section": "DISK_ENCRYPTION", "page-size": "200"}, "items": "results"},
				{"kind": "each", "test": P("diskEncryption.bootPartitionEncryptionDetails.partitionFileVault2State", "eq", "ENCRYPTED")}, "id"),
		]},
	"generic_rest": {"title": "Generic REST API", "auth": "configurable", "needs": [],
		"help": "Define your own checks in Extra settings: {\"auth\": \"bearer\", \"tests\": [{\"code\", \"title\", \"scf\", \"severity\", \"request\", \"rule\", \"resource\"}]} using the same rule language.",
		"tests": []},
}


def options():
	return "\n".join(v["title"] for v in CATALOG.values())


def by_title(title):
	return next((k for k, v in CATALOG.items() if v["title"] == title), None)
