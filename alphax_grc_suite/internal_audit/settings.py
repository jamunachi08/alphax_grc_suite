import frappe
from frappe.utils import cint

DEFAULTS = {"ia_cycle_critical": 12, "ia_cycle_high": 12, "ia_cycle_medium": 24, "ia_cycle_low": 36,
	"ia_days_critical": 30, "ia_days_high": 25, "ia_days_medium": 20, "ia_days_low": 15, "ia_due_soon_days": 30, "ia_auto_draft_min": 1}


def get(key):
	val = frappe.db.get_single_value("GRC Settings", key)
	if val in (None, "", 0) and key in DEFAULTS:
		return DEFAULTS[key]
	return val


def cycle_months(rating):
	return cint(get(f"ia_cycle_{(rating or 'medium').lower()}")) or 24


def planned_days(rating):
	return cint(get(f"ia_days_{(rating or 'medium').lower()}")) or 20
