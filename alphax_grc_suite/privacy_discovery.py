# Copyright (c) 2026, Neotec Integrated Solutions
"""PDPL personal data discovery: finds fields that hold personal data across every record type on this site, by
field name and by sampling values against Saudi and general patterns. Values are never stored, only counts."""

import re

import frappe
from frappe import _
from frappe.utils import cint, now_datetime

SAMPLE = 200
SKIP_MODULES = {"Core", "Desk", "Email", "Custom", "Website", "Printing", "Integrations", "Automation", "Social", "Workflow", "Geo", "Data Migration"}
SKIP_DOCTYPES = {"GRC Personal Data Field", "GRC Data Discovery Run", "GRC Consent Record", "Version", "Access Log", "Activity Log", "Error Log", "Comment"}
TEXT_TYPES = {"Data", "Small Text", "Text", "Long Text", "Phone", "Date", "Read Only", "Password"}

# (regex on field name, category, sensitive)
NAME_RULES = [
	(r"(^|_)(national_id|nationalid|iqama|id_number|id_no|nid|passport|civil_id|border_no|identity|resident_id)", "Identity number", 0),
	(r"(^|_)(email|e_mail|email_id)(_|$)", "Contact", 0),
	(r"(^|_)(phone|mobile|cell|whatsapp|telephone|contact_no)", "Contact", 0),
	(r"(^|_)(iban|bank_ac|account_no|account_number|card_no|card_number)", "Financial", 0),
	(r"(^|_)(salary|ctc|wage|net_pay|gross_pay)", "Employment", 0),
	(r"(^|_)(date_of_birth|dob|birth_date|birthday)", "Demographic", 0),
	(r"(^|_)(gender|nationality|marital_status)", "Demographic", 0),
	(r"(^|_)(religion|sect|ethnic)", "Demographic", 1),
	(r"(^|_)(blood_group|medical|health|allerg|disab|diagnos)", "Health", 1),
	(r"(^|_)(fingerprint|biometric|face_id|iris)", "Biometric", 1),
	(r"(^|_)(address_line|address|city|location|latitude|longitude|gps)", "Location", 0),
	(r"(^|_)(ip_address|device_id|mac_address)", "Online identifier", 0),
	(r"(^|_)(credit_score|criminal|genetic)", "Other", 1),
]

# (name, regex on the value, category)
VALUE_RULES = [
	("Saudi ID or Iqama number", re.compile(r"^[12]\d{9}$"), "Identity number"),
	("Saudi IBAN", re.compile(r"^SA\d{22}$"), "Financial"),
	("Saudi mobile number", re.compile(r"^(\+?966|00966|0)?5\d{8}$"), "Contact"),
	("Email address", re.compile(r"^[^@\s]+@[^@\s]+\.[a-z]{2,}$", re.I), "Contact"),
	("Payment card number", re.compile(r"^\d{13,19}$"), "Financial"),
]


def _luhn(n):
	total, alt = 0, False
	for d in reversed(n):
		k = int(d)
		if alt:
			k = k * 2 - 9 if k > 4 else k * 2
		total, alt = total + k, not alt
	return total % 10 == 0


def match_value(v):
	s = re.sub(r"[\s\-]", "", str(v or ""))
	if not s:
		return None
	for name, rx, cat in VALUE_RULES:
		if rx.match(s) and (name != "Payment card number" or _luhn(s)):
			return name, cat
	return None


def match_name(fieldname):
	for rx, cat, sens in NAME_RULES:
		if re.search(rx, fieldname or "", re.I):
			return cat, sens
	return None


def scan(triggered_by="Manual"):
	run = frappe.get_doc({"doctype": "GRC Data Discovery Run", "started_on": now_datetime(), "triggered_by": triggered_by, "status": "Completed"})
	found = new = scanned = 0
	for dt in frappe.get_all("DocType", filters={"issingle": 0, "is_virtual": 0}, fields=["name", "module"]):
		if dt.module in SKIP_MODULES or dt.name in SKIP_DOCTYPES:
			continue
		try:
			total = frappe.db.count(dt.name)
		except Exception:
			continue
		if not total:
			continue
		scanned += 1
		meta = frappe.get_meta(dt.name)
		for df in meta.fields:
			if df.fieldtype not in TEXT_TYPES or df.fieldtype == "Password":
				continue
			by_name = match_name(df.fieldname)
			sample, hits, pattern, cat_v = [], 0, None, None
			if df.fieldtype != "Date":
				try:
					sample = frappe.db.sql(f"select `{df.fieldname}` from `tab{dt.name}` where ifnull(`{df.fieldname}`, '') != '' limit {SAMPLE}", pluck=True)
				except Exception:
					sample = []
				counts = {}
				for v in sample:
					m = match_value(v)
					if m:
						counts[m] = counts.get(m, 0) + 1
				if counts:
					(pattern, cat_v), hits = max(counts.items(), key=lambda x: x[1])
			by_value = sample and hits >= max(1, len(sample) // 5)
			if not by_name and not by_value:
				continue
			cat, sens = by_name if by_name else (cat_v, 0)
			key = f"{dt.name}.{df.fieldname}"[:140]
			vals = {"document_type": dt.name, "fieldname": df.fieldname, "field_label": df.label, "module": dt.module,
				"detected_by": "Field name and content" if by_name and by_value else "Field name" if by_name else "Content pattern",
				"record_count": total, "rows_checked": len(sample), "rows_matched": hits, "pattern": pattern, "last_seen": now_datetime()}
			found += 1
			if frappe.db.exists("GRC Personal Data Field", key):
				frappe.db.set_value("GRC Personal Data Field", key, vals, update_modified=False)
			else:
				frappe.get_doc(dict(vals, doctype="GRC Personal Data Field", field_key=key, category=cat or "Other", sensitive=sens,
					status="New", first_found=now_datetime())).insert(ignore_permissions=True)
				new += 1
	run.doctypes_scanned, run.fields_found, run.new_fields = scanned, found, new
	run.sensitive_fields = frappe.db.count("GRC Personal Data Field", {"sensitive": 1, "status": ["!=", "Not Personal Data"]})
	run.unmapped_fields = frappe.db.count("GRC Personal Data Field", {"processing_activity": ["is", "not set"], "status": ["!=", "Not Personal Data"]})
	run.finished_on = now_datetime()
	run.summary = _("{0} record types scanned; {1} personal data fields ({2} new, {3} sensitive); {4} not yet linked to a processing activity.").format(
		scanned, found, new, run.sensitive_fields, run.unmapped_fields)
	run.insert(ignore_permissions=True)
	return run


@frappe.whitelist()
def run_now():
	frappe.only_for(("System Manager", "GRC Manager", "Data Protection Officer"))
	return scan(f"Manual ({frappe.session.user})").name


def weekly():
	try:
		scan("Schedule (Weekly)")
	except Exception:
		frappe.log_error(title="Personal data discovery failed")
