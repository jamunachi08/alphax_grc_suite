"""Built-in continuous control checks that run against live Frappe/ERPNext data.

Each check returns a list of violation dicts (empty list = pass). A check that
cannot run on this site (doctype or column missing) raises SkipCheck.
Register new checks with @check("key", "Title", "description").
"""

import frappe
from frappe.utils import add_days, cint, flt, getdate, nowdate

REGISTRY = {}


class SkipCheck(Exception):
	pass


def check(key, title, description):
	def wrap(fn):
		REGISTRY[key] = {"fn": fn, "title": title, "description": description}
		return fn

	return wrap


def _need(doctype, *columns):
	if not frappe.db.exists("DocType", doctype):
		raise SkipCheck(f"{doctype} is not installed")
	for col in columns:
		if not frappe.db.has_column(doctype, col):
			raise SkipCheck(f"{doctype}.{col} not available")


def _sys_setting(field):
	try:
		return frappe.db.get_single_value("System Settings", field)
	except Exception:
		return None


# ── Identity & access ─────────────────────────────────────────────────────

@check("iam_dormant_users", "Dormant enabled users (90+ days)",
	"Enabled system users who have not logged in for 90 days or never logged in after 30 days.")
def iam_dormant_users():
	cutoff = add_days(nowdate(), -90)
	new_cutoff = add_days(nowdate(), -30)
	rows = frappe.db.sql(
		"""select name, full_name, last_login, creation from `tabUser`
		where enabled=1 and user_type='System User' and name not in ('Administrator','Guest')
		and ((last_login is not null and last_login < %s) or (last_login is null and creation < %s))""",
		(cutoff, new_cutoff),
		as_dict=True,
	)
	return [{"user": r.name, "name": r.full_name, "last_login": str(r.last_login or "never")} for r in rows]


@check("iam_privileged_users", "Excessive System Manager assignments",
	"More than 3 enabled users hold System Manager (privileged access should be minimal).")
def iam_privileged_users():
	users = frappe.db.sql(
		"""select distinct u.name from `tabUser` u join `tabHas Role` r on r.parent=u.name and r.parenttype='User'
		where r.role='System Manager' and u.enabled=1 and u.name not in ('Administrator','Guest')""",
		pluck=True,
	)
	return [{"user": u} for u in users] if len(users) > 3 else []


@check("iam_leavers_enabled", "Leavers with active accounts",
	"Employees marked Left/Inactive whose linked user account is still enabled.")
def iam_leavers_enabled():
	_need("Employee", "user_id", "status")
	rows = frappe.db.sql(
		"""select e.name employee, e.employee_name, e.user_id, e.relieving_date from `tabEmployee` e
		join `tabUser` u on u.name=e.user_id where e.status in ('Left','Inactive') and u.enabled=1""",
		as_dict=True,
	)
	return [{k: str(v) if v else "" for k, v in r.items()} for r in rows]


@check("iam_password_policy", "Password policy strength",
	"System Settings must enforce the password policy with a minimum strength score of 2 or higher.")
def iam_password_policy():
	enabled = cint(_sys_setting("enable_password_policy"))
	score = cint(_sys_setting("minimum_password_score"))
	if enabled and score >= 2:
		return []
	return [{"setting": "enable_password_policy", "value": enabled, "minimum_password_score": score}]


@check("iam_two_factor", "Two-factor authentication",
	"Two-factor authentication must be enabled in System Settings.")
def iam_two_factor():
	return [] if cint(_sys_setting("enable_two_factor_auth")) else [{"setting": "enable_two_factor_auth", "value": 0}]


@check("iam_session_expiry", "Session timeout",
	"Desk sessions must expire within 12 hours of inactivity.")
def iam_session_expiry():
	raw = (_sys_setting("session_expiry") or "").strip()
	try:
		h, m = (raw.split(":") + ["0"])[:2]
		hours = cint(h) + cint(m) / 60.0
	except Exception:
		return [{"setting": "session_expiry", "value": raw}]
	return [] if 0 < hours <= 12 else [{"setting": "session_expiry", "value": raw}]


# ── Segregation of duties (ERPNext) ───────────────────────────────────────

def _self_approved(doctype, days=30, amount_field=None, min_amount=0):
	_need(doctype)
	since = add_days(nowdate(), -days)
	cond = ""
	if amount_field and frappe.db.has_column(doctype, amount_field):
		cond = f" and `{amount_field}` >= {flt(min_amount)}"
	rows = frappe.db.sql(
		f"""select name, owner, modified_by, modified from `tab{doctype}`
		where docstatus=1 and owner=modified_by and owner != 'Administrator' and modified >= %s {cond}
		limit 500""",
		since,
		as_dict=True,
	)
	return [{"document": r.name, "user": r.owner, "submitted": str(r.modified)} for r in rows]


@check("sod_purchase_order", "Purchase Orders created and submitted by the same user",
	"Purchase Orders in the last 30 days where the creator also submitted the document.")
def sod_purchase_order():
	return _self_approved("Purchase Order", amount_field="base_grand_total")


@check("sod_payment_entry", "Payments created and submitted by the same user",
	"Payment Entries in the last 30 days where the creator also submitted the document.")
def sod_payment_entry():
	return _self_approved("Payment Entry", amount_field="base_paid_amount")


@check("sod_journal_entry", "Journal Entries created and posted by the same user",
	"Journal Entries in the last 30 days where the creator also submitted the entry.")
def sod_journal_entry():
	return _self_approved("Journal Entry", amount_field="total_debit")


# ── Financial controls (ERPNext) ──────────────────────────────────────────

@check("fin_duplicate_supplier_invoice", "Possible duplicate supplier invoices",
	"Submitted Purchase Invoices from the same supplier with the same supplier invoice number.")
def fin_duplicate_supplier_invoice():
	_need("Purchase Invoice", "bill_no")
	rows = frappe.db.sql(
		"""select supplier, bill_no, count(*) n, group_concat(name) docs from `tabPurchase Invoice`
		where docstatus=1 and ifnull(bill_no,'')!='' and is_return=0
		group by supplier, bill_no having count(*)>1 limit 200""",
		as_dict=True,
	)
	return [dict(r) for r in rows]


@check("fin_weekend_journals", "Manual journals posted on weekends",
	"Submitted Journal Entries in the last 30 days with a Friday or Saturday posting date (KSA weekend).")
def fin_weekend_journals():
	_need("Journal Entry")
	since = add_days(nowdate(), -30)
	rows = frappe.db.sql(
		"""select name, posting_date, owner, total_debit from `tabJournal Entry`
		where docstatus=1 and posting_date >= %s and dayofweek(posting_date) in (6,7)
		and voucher_type in ('Journal Entry','Adjustment Entry') limit 500""",
		since,
		as_dict=True,
	)
	return [{k: str(v) for k, v in r.items()} for r in rows]


@check("fin_supplier_bank_changes", "Supplier bank account changes",
	"Bank Account records linked to suppliers changed in the last 7 days (verify by call-back).")
def fin_supplier_bank_changes():
	_need("Bank Account", "party_type")
	since = add_days(nowdate(), -7)
	rows = frappe.db.sql(
		"""select name, party, modified, modified_by from `tabBank Account`
		where party_type='Supplier' and modified >= %s""",
		since,
		as_dict=True,
	)
	return [{k: str(v) for k, v in r.items()} for r in rows]


@check("fin_backdated_entries", "Back-dated postings",
	"GL-impacting documents submitted in the last 7 days with posting dates more than 30 days earlier.")
def fin_backdated_entries():
	out = []
	since = add_days(nowdate(), -7)
	for dt in ("Journal Entry", "Sales Invoice", "Purchase Invoice", "Payment Entry"):
		if not frappe.db.exists("DocType", dt):
			continue
		rows = frappe.db.sql(
			f"""select name, posting_date, modified, owner from `tab{dt}`
			where docstatus=1 and modified >= %s and datediff(modified, posting_date) > 30 limit 100""",
			since,
			as_dict=True,
		)
		out += [{"doctype": dt, **{k: str(v) for k, v in r.items()}} for r in rows]
	if not out and not frappe.db.exists("DocType", "Journal Entry"):
		raise SkipCheck("ERPNext accounting not installed")
	return out


# ── GRC programme hygiene ─────────────────────────────────────────────────

@check("grc_policies_overdue", "Policies past review date",
	"Published policies whose next review date has passed.")
def grc_policies_overdue():
	return frappe.get_all("GRC Policy", filters={"status": "Published", "next_review_date": ("<", nowdate())},
		fields=["name", "title", "next_review_date", "policy_owner"])


@check("grc_evidence_expired", "Expired evidence on key controls",
	"Key controls whose most recent evidence has expired or that have no evidence at all.")
def grc_evidence_expired():
	out = []
	for c in frappe.get_all("GRC Control", filters={"is_key_control": 1, "status": ("not in", ("Retired", "Draft"))},
			fields=["name", "title"]):
		ok = frappe.db.exists("GRC Evidence", {"control": c.name, "status": ("in", ("Valid", "Expiring")),
			"review_status": ("!=", "Rejected")})
		if not ok:
			out.append({"control": c.name, "title": c.title})
	return out


@check("grc_risks_unreviewed", "Risks overdue for review",
	"Open risks whose next review date has passed.")
def grc_risks_unreviewed():
	return frappe.get_all("GRC Risk", filters={"status": ("!=", "Closed"), "next_review_date": ("<", nowdate())},
		fields=["name", "title", "risk_owner", "next_review_date"])


@check("grc_residency", "Data residency exceptions",
	"Assets whose classification requires in-Kingdom hosting but are hosted outside the Kingdom.")
def grc_residency():
	return frappe.get_all("GRC Asset", filters={"residency_issue": 1, "status": "Active"},
		fields=["name", "asset_name", "classification", "hosting"])


@check("grc_vendor_dpa", "Vendors handling personal data without a DPA",
	"Active third parties with personal-data access but no data processing agreement on file.")
def grc_vendor_dpa():
	return frappe.get_all("GRC Third Party", filters={"status": ("in", ("Active", "Onboarding")), "has_dpa": 0,
		"data_access": ("in", ("Personal Data", "Sensitive Personal Data"))}, fields=["name", "data_access"])


@check("grc_error_log_spike", "Server error spike",
	"More than 50 server errors logged in the last 24 hours (possible attack or instability).")
def grc_error_log_spike():
	since = add_days(nowdate(), -1)
	n = frappe.db.count("Error Log", {"creation": (">=", since)})
	return [{"errors_24h": n}] if n > 50 else []


@check("bcm_dependency_gaps", "Recovery dependency gaps",
	"Approved business impact analyses where a supporting asset cannot recover within the process RTO/RPO.")
def bcm_dependency_gaps():
	return frappe.get_all("GRC Business Impact Analysis", filters={"status": "Approved", "gap_count": (">", 0)},
		fields=["name", "process_name", "rto_hours", "gap_count"])
