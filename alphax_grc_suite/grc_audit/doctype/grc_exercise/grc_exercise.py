# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document

from alphax_grc_suite.utils.scoring import sla_due

# AlphaX tabletop scripts: objective, then timed injects, then questions for the room.
SCRIPTS = {
	"Ransomware on core ERP": """Objective: test detection, containment, backup restore and regulator notification.
Inject 1 (T+0): Finance reports encrypted files on the ERP file server; a ransom note names the company.
Inject 2 (T+1h): EDR shows the same binary on 14 servers; the backup console shows last night's job failed.
Inject 3 (T+4h): An attacker posts sample payroll records on a leak site.
Questions: Who declares the incident? When do we isolate the network? Which restore point do we trust? Is the 72-hour SDAIA clock running? Who talks to staff, customers and NCA?""",
	"Phishing and credential theft": """Objective: test reporting culture, account containment and mailbox investigation.
Inject 1: Three staff report a fake Microsoft 365 login page; one admits entering credentials.
Inject 2: Sign-in logs show a login from abroad with MFA approved by push fatigue.
Inject 3: Inbox rules forward invoices to an external address.
Questions: How fast can we revoke sessions and reset? Which data did the mailbox hold? Do we need to notify customers?""",
	"Unauthorised API access": """Objective: test API key management, logging and customer data exposure analysis.
Inject 1: A developer finds an integration API key in a public code repository.
Inject 2: API logs show bulk customer record downloads from an unknown IP over 3 days.
Questions: Can we tell which records were read? How do we rotate keys without breaking integrations? Is this a reportable breach?""",
	"VPN appliance compromise": """Objective: test vulnerability response on edge devices and lateral movement detection.
Inject 1: A vendor advisory rates a VPN flaw critical with active exploitation.
Inject 2: The appliance shows unknown admin sessions and a new local account.
Questions: Who owns the patch decision? Can we take VPN down? How do we hunt for lateral movement?""",
	"Monitoring (SIEM) integration failure": """Objective: test detection of silent monitoring gaps and third-party accountability.
Inject 1: The managed SOC's weekly report shows zero alerts from the ERP for 10 days.
Inject 2: The log forwarder certificate expired after a supplier change.
Questions: How would we have noticed? What contract terms apply? What do we tell auditors about the gap?""",
	"Personal data breach (PDPL)": """Objective: rehearse the PDPL breach process end to end.
Inject 1: A spreadsheet with 5,000 customer national IDs and phone numbers is emailed to the wrong partner.
Inject 2: The partner confirms receipt but cannot confirm deletion.
Questions: Is notification to SDAIA required and by when? Do we inform the individuals? What goes in the breach record?""",
	"Cloud provider outage": """Objective: test continuity of a SaaS or cloud-hosted service.
Inject 1: The primary region of our cloud provider is unavailable; ETA unknown.
Inject 2: Six hours later the outage continues and month-end closing is due tomorrow.
Questions: Is the RTO met? Can we fail over inside the Kingdom? Who approves manual workarounds?""",
	"Insider data exfiltration": """Objective: test detection and HR/legal coordination for a departing employee.
Inject 1: DLP alerts on a resigning sales manager uploading the customer list to personal storage.
Inject 2: The employee's last day is tomorrow and access is still active.
Questions: Who decides on immediate access removal? How is evidence preserved? Which legal steps apply?""",
}


class GRCExercise(Document):
	def validate(self):
		if self.scenario and not (self.script or "").strip():
			self.script = SCRIPTS.get(self.scenario)

	@frappe.whitelist()
	def raise_findings(self):
		created = 0
		for row in self.observations:
			if row.finding or row.severity == "Observation":
				continue
			f = frappe.get_doc({
				"doctype": "GRC Finding", "title": _("Exercise: {0}").format(row.observation)[:140],
				"severity": row.severity, "source_type": "Self-Identified", "source_doctype": self.doctype,
				"source_name": self.name, "condition": row.observation, "finding_owner": self.facilitator,
				"due_date": sla_due(row.severity),
			}).insert(ignore_permissions=True)
			row.finding = f.name
			created += 1
		self.save()
		return created
