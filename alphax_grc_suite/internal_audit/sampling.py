# Copyright (c) 2026, Neotec Integrated Solutions
"""Statistical sample sizes (Poisson approximation, as used in attribute and monetary-unit sampling tables)."""

import math

import frappe
from frappe import _
from frappe.utils import cint, flt


def _poisson_cdf(k, lam):
	term = math.exp(-lam)
	total = term
	for i in range(1, k + 1):
		term *= lam / i
		total += term
	return total


def attribute_size(confidence, tolerable_pct, expected_pct=0, population=0):
	alpha = 1 - flt(confidence) / 100
	t, e = flt(tolerable_pct) / 100, flt(expected_pct) / 100
	if not 0 < t < 1:
		frappe.throw(_("Tolerable deviation rate must be between 0 and 100%."))
	if e >= t:
		frappe.throw(_("Expected deviation rate must be below the tolerable rate."))
	n = 1
	while n < 5000:
		k = math.ceil(n * e) if e else 0
		if _poisson_cdf(k, n * t) <= alpha:
			break
		n += 1
	k = math.ceil(n * e) if e else 0
	population = cint(population)
	fpc = False
	if population and n > population * 0.1:
		n = math.ceil(n / (1 + n / population))
		fpc = True
	n = min(n, population) if population else n
	basis = (f"Attribute sampling, {cint(confidence)}% confidence, tolerable {flt(tolerable_pct)}%, expected {flt(expected_pct)}%: "
		f"smallest n where P(deviations <= {k}) at the tolerable rate is at most {round(alpha * 100, 1)}%"
		+ (" (finite population correction applied)" if fpc else "") + f". Allowable deviations: {k}.")
	return n, basis


def monetary_unit_size(confidence, population_value, tolerable_pct, expected_pct=0):
	alpha = 1 - flt(confidence) / 100
	rf = -math.log(alpha)
	t, e = flt(tolerable_pct) / 100, flt(expected_pct) / 100
	if not 0 < t < 1 or e >= t:
		frappe.throw(_("Check the tolerable and expected misstatement percentages."))
	n = math.ceil(rf / (t - e))
	interval = flt(population_value) / n if flt(population_value) else 0
	basis = (f"Monetary unit sampling, {cint(confidence)}% confidence (reliability factor {round(rf, 2)} for zero errors), "
		f"tolerable {flt(tolerable_pct)}%, expected {flt(expected_pct)}%: n = RF / (tolerable - expected)"
		+ (f"; sampling interval SAR {interval:,.0f}" if interval else "") + ". Conservative approximation; review for large expected misstatement.")
	return n, basis


@frappe.whitelist()
def calculate(procedure):
	doc = frappe.get_doc("GRC Audit Procedure", procedure)
	doc.check_permission("write")
	method = doc.sampling_method
	if method == "Statistical - Attribute":
		n, basis = attribute_size(doc.confidence_level or 95, doc.tolerable_rate or 5, doc.expected_rate or 0, doc.population)
	elif method == "Statistical - Monetary Unit":
		n, basis = monetary_unit_size(doc.confidence_level or 95, doc.population_value, doc.tolerable_rate or 5, doc.expected_rate or 0)
	elif method == "Full Population":
		n, basis = cint(doc.population), "Full population tested"
	else:
		from alphax_grc_suite.utils.sampling import suggested_size

		freq = frappe.db.get_value("GRC Control", doc.control, "frequency") if doc.control else None
		n = suggested_size(freq, doc.population)
		basis = f"{method} selection; size from control frequency ({freq or 'n/a'}) and population {cint(doc.population) or 'n/a'}"
	doc.db_set({"sample_size": n, "sample_basis": basis})
	return {"sample_size": n, "basis": basis}
