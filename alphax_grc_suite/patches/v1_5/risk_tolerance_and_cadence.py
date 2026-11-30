"""1.5: compute tolerance, review cadence and KRI reading schedule for existing records.
Existing next-review dates are kept unless the new rating cadence would bring the review sooner."""

import frappe
from frappe.utils import getdate

from alphax_grc_suite.grc_risk.doctype.grc_kri.grc_kri import next_due
from alphax_grc_suite.grc_risk.doctype.grc_risk.grc_risk import next_review, tolerance_for


def execute():
	for r in frappe.get_all("GRC Risk", filters={"status": ("!=", "Closed")},
			fields=["name", "category", "residual_score", "residual_rating", "next_review_date", "last_reviewed_on"]):
		tol = tolerance_for(r.category)
		cadence = next_review(r.residual_rating, r.last_reviewed_on)
		values = {"tolerance_threshold": tol, "above_tolerance": 1 if (r.residual_score or 0) > tol else 0}
		if not r.next_review_date or getdate(cadence) < getdate(r.next_review_date):
			values["next_review_date"] = cadence
		frappe.db.set_value("GRC Risk", r.name, values, update_modified=False)
	for k in frappe.get_all("GRC KRI", fields=["name", "last_measured_on", "creation", "source"]):
		due = next_due(k.last_measured_on or k.creation, "Monthly")
		frappe.db.set_value("GRC KRI", k.name, {"frequency": "Monthly", "notify_on": "Amber or Red", "next_reading_due": due,
			"reading_overdue": 1 if k.source != "Automated Check" and getdate(due) < getdate() else 0}, update_modified=False)
