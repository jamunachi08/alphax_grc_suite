"""Append-only, hash-chained decision ledger.

Every entry stores the hash of the previous entry, so editing or deleting any
row breaks the chain and `verify_chain` reports exactly where.
"""

import hashlib
import json

import frappe
from frappe import _
from frappe.utils import now_datetime

FIELDS = ("event_type", "event_time", "reference_doctype", "reference_name", "actor",
	"previous_value", "current_value", "summary", "payload", "prev_hash")


def _digest(values):
	canonical = json.dumps({k: str(values.get(k) or "") for k in FIELDS}, sort_keys=True, ensure_ascii=False)
	return hashlib.sha256(canonical.encode()).hexdigest()


def record(event_type, ref_doctype=None, ref_name=None, previous=None, current=None, summary=None, payload=None):
	try:
		last = frappe.db.sql("""select entry_hash from `tabGRC Ledger Entry` order by creation desc, name desc limit 1 for update""")
		values = {
			"event_type": event_type, "event_time": now_datetime(), "reference_doctype": ref_doctype,
			"reference_name": ref_name, "actor": frappe.session.user if frappe.session else "Administrator",
			"previous_value": None if previous is None else str(previous)[:140],
			"current_value": None if current is None else str(current)[:140],
			"summary": (summary or "")[:1000] or None,
			"payload": json.dumps(payload, default=str) if payload else None,
			"prev_hash": last[0][0] if last else "GENESIS",
		}
		values["entry_hash"] = _digest(values)
		doc = frappe.get_doc({"doctype": "GRC Ledger Entry", **values})
		doc.flags.ledger_write = True
		doc.insert(ignore_permissions=True)
		return doc.name
	except Exception:
		frappe.log_error(title=f"GRC ledger write failed: {event_type}")


@frappe.whitelist()
def verify_chain(limit=None):
	"""Recompute every hash in order. Returns ok flag and the first broken entry, if any."""
	frappe.has_permission("GRC Ledger Entry", "read", throw=True)
	rows = frappe.get_all("GRC Ledger Entry", fields=["name", "entry_hash", *FIELDS], order_by="creation asc, name asc",
		limit=int(limit) if limit else 0)
	prev = "GENESIS"
	for i, r in enumerate(rows):
		if (r.prev_hash or "") != prev:
			return {"ok": False, "checked": i, "broken_at": r.name, "reason": _("Previous-hash link does not match")}
		if _digest(r) != r.entry_hash:
			return {"ok": False, "checked": i, "broken_at": r.name, "reason": _("Entry content was altered")}
		prev = r.entry_hash
	return {"ok": True, "checked": len(rows), "head": prev}
