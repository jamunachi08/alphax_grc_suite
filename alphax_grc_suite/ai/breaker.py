# Copyright (c) 2026, Neotec Integrated Solutions
"""Pause an AI provider that keeps failing, so the app stops queueing calls that cannot succeed.

Only connection and server errors count (a timeout, a 5xx, a refused connection), not a bad request. After the configured
number of consecutive failures the provider is paused for a few minutes for everyone; calls go to the next allowed provider,
and automations skip their run with the reason. A success resets the count.
"""

import frappe
from frappe.utils import cint

PREFIX = "grc_ai_breaker:"


def _limits():
	try:
		g = lambda k: cint(frappe.db.get_single_value("GRC Settings", k))
		return max(g("ai_breaker_failures") or 3, 1), max(g("ai_breaker_minutes") or 5, 1)
	except Exception:
		return 3, 5


def paused(provider):
	if not provider:
		return None
	try:
		until = frappe.cache.get_value(f"{PREFIX}paused:{provider}", expires=True)
	except Exception:
		return None
	return until or None


def failed(provider, error=""):
	if not provider:
		return
	n, minutes = _limits()
	try:
		key = f"{PREFIX}count:{provider}"
		count = cint(frappe.cache.get_value(key, expires=True)) + 1
		frappe.cache.set_value(key, count, expires_in_sec=3600)
		if count >= n:
			until = frappe.utils.add_to_date(frappe.utils.now_datetime(), minutes=minutes, as_string=True)
			frappe.cache.set_value(f"{PREFIX}paused:{provider}", until, expires_in_sec=minutes * 60)
			frappe.cache.delete_value(key)
			frappe.log_error(title=f"AI provider paused: {provider}", message=f"{count} failures in a row; paused until {until}.\n{error}"[:2000])
	except Exception:
		pass


def succeeded(provider):
	if not provider:
		return
	try:
		frappe.cache.delete_value(f"{PREFIX}count:{provider}")
	except Exception:
		pass


def reset(provider):
	try:
		frappe.cache.delete_value(f"{PREFIX}count:{provider}")
		frappe.cache.delete_value(f"{PREFIX}paused:{provider}")
	except Exception:
		pass


def counts(exc):
	"""Does this exception mean the provider itself is failing?"""
	import requests

	if isinstance(exc, (requests.exceptions.ConnectionError, requests.exceptions.Timeout)):
		return True
	if isinstance(exc, requests.exceptions.HTTPError) and getattr(exc, "response", None) is not None:
		return exc.response.status_code >= 500 or exc.response.status_code == 429
	return False


@frappe.whitelist()
def status(provider):
	frappe.has_permission("GRC AI Provider", "read", throw=True)
	return {"paused_until": paused(provider)}


@frappe.whitelist()
def reset_pause(provider):
	frappe.has_permission("GRC AI Provider", "write", throw=True)
	reset(provider)
	return True
