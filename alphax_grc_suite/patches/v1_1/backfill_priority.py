import frappe

from alphax_grc_suite.utils.priority import score_finding


def execute():
	"""Compute priority for findings created before 1.1 (no ledger events: this is a backfill)."""
	for name in frappe.get_all("GRC Finding", filters={"priority_band": ("is", "not set")}, pluck="name"):
		doc = frappe.get_doc("GRC Finding", name)
		score, band, basis = score_finding(doc)
		frappe.db.set_value("GRC Finding", name, {"priority_score": score, "priority_band": band, "priority_basis": basis},
			update_modified=False)
