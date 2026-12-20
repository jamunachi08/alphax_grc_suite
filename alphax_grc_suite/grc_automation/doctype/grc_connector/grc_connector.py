# Copyright (c) 2026, Neotec Integrated Solutions

import json

import frappe
from frappe import _
from frappe.model.document import Document

from alphax_grc_suite.connectors.catalog import CATALOG, by_title

RUN_ROLES = ("System Manager", "GRC Manager")


class GRCConnector(Document):
	def get_type_key(self):
		key = by_title(self.connector_type)
		if not key:
			frappe.throw(_("Unknown system: {0}").format(self.connector_type))
		return key

	def extra(self):
		try:
			return json.loads(self.extra_settings or "{}")
		except ValueError:
			frappe.throw(_("Extra settings must be valid JSON."))

	def validate(self):
		key = self.get_type_key()
		self.extra()
		if self.base_url and not self.base_url.startswith(("https://", "http://localhost")):
			frappe.throw(_("The base URL must use HTTPS."))
		from alphax_grc_suite.connectors.engine import tests_for

		catalog = {t["code"]: t for t in tests_for(self)}
		keep = {r.test_code: r for r in self.tests if r.test_code in catalog}
		self.set("tests", [])
		for code, t in catalog.items():
			old = keep.get(code)
			self.append("tests", {"test_code": code, "title": t.get("title"), "severity": t.get("severity"), "references": t.get("refs"),
				"enabled": old.enabled if old else 1, "last_status": old.last_status if old else None,
				"last_violations": old.last_violations if old else 0, "last_run_on": old.last_run_on if old else None})
		if self.enabled:
			missing = [n for n in CATALOG[key].get("needs", []) if not self._has(n)]
			if missing:
				frappe.throw(_("Fill these before enabling: {0}").format(", ".join(missing)))

	def _has(self, need):
		if need in ("client_secret", "api_token"):
			return bool(self.get(need)) or bool(self.get_password(need, raise_exception=False))
		if need in ("tenant", "client_id", "username", "region"):
			return bool(self.get(need))
		return bool(self.extra().get(need))

	@frappe.whitelist()
	def run_now(self):
		if not set(frappe.get_roles()) & set(RUN_ROLES):
			frappe.throw(_("Only a GRC Manager can run connectors."), frappe.PermissionError)
		from alphax_grc_suite.connectors.engine import run_connector

		return run_connector(self.name, f"Manual ({frappe.session.user})")


@frappe.whitelist()
def setup_help(connector_type):
	key = by_title(connector_type)
	if not key:
		return {}
	d = CATALOG[key]
	return {"help": d.get("help"), "needs": d.get("needs", []), "base_url": d.get("base_url"),
		"tests": [{"code": t["code"], "title": t["title"], "severity": t["severity"], "refs": t.get("refs")} for t in d["tests"]]}
