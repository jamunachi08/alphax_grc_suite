# Copyright (c) 2026, Neotec Integrated Solutions
import frappe
from frappe.model.document import Document
from frappe.utils import add_months, nowdate


class GRCGlobalPolicy(Document):
	def validate(self):
		if self.review_cycle_months is not None and self.review_cycle_months < 0:
			frappe.throw("Review Cycle (Months) cannot be negative.")
		self._dedupe_mappings()

	def _dedupe_mappings(self):
		seen = set()
		kept = []
		for row in self.get("framework_mappings") or []:
			key = (row.framework, (row.reference or "").strip().lower())
			if key in seen:
				continue
			seen.add(key)
			kept.append(row)
		if len(kept) != len(self.get("framework_mappings") or []):
			self.set("framework_mappings", kept)
			for idx, row in enumerate(kept, start=1):
				row.idx = idx

	def adopt_for_client(self, client: str | None = None, owner: str | None = None):
		"""Create a draft GRC Policy from this library entry (client-scoped when a client is given).
		Returns (policy, created). Safe to re-run: an existing policy with the same title is reused."""
		filters = {"title": self.policy_title}
		if client:
			filters["client"] = client
		existing = frappe.db.get_value("GRC Policy", filters)
		if existing:
			return frappe.get_doc("GRC Policy", existing), False
		code = (self.policy_code or frappe.scrub(self.policy_title).upper()[:20]).replace(" ", "-")
		if client:
			code = f"{code}-{frappe.scrub(client).upper()[:12]}"
		policy = frappe.new_doc("GRC Policy")
		policy.update({
			"policy_code": code, "title": self.policy_title, "client": client, "version": "1.0",
			"status": "Draft", "document_type": "Policy", "policy_owner": owner,
			"review_months": self.review_cycle_months or 12,
			"requires_acknowledgement": self.acknowledgement_required or 0,
			"content": self.summary or self.purpose or "",
			"policy_category": self.category if self.category and frappe.db.exists("GRC Policy Category", self.category) else None,
		})
		policy.flags.ignore_permissions = True
		policy.flags.ignore_mandatory = True
		policy.insert(ignore_permissions=True)
		return policy, True
