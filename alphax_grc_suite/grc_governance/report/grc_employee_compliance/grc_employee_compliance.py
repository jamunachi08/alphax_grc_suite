import frappe
from frappe import _


def execute(filters=None):
	f = frappe._dict(filters or {})
	users = frappe.get_all("User", filters={"enabled": 1, "user_type": "System User", "name": ("not in", ("Administrator", "Guest"))},
		fields=["name", "full_name"])
	emp = {}
	if frappe.db.exists("DocType", "Employee"):
		for e in frappe.get_all("Employee", filters={"user_id": ("is", "set"), "status": "Active"}, fields=["user_id", "department", "designation"]):
			emp[e.user_id] = e
	ack = {}
	for r in frappe.db.sql("""select user, sum(status='Pending') pending, sum(status='Pending' and is_overdue=1) overdue,
			sum(status='Acknowledged') done from `tabGRC Policy Acknowledgement` group by user""", as_dict=True):
		ack[r.user] = r
	tr = {}
	for r in frappe.db.sql("""select user, sum(status='Assigned') due, sum(status='Assigned' and is_overdue=1) overdue,
			sum(status='Completed') done, sum(status='Failed') failed from `tabGRC Training Record` group by user""", as_dict=True):
		tr[r.user] = r
	rows = []
	for u in users:
		e = emp.get(u.name) or {}
		if f.department and e.get("department") != f.department:
			continue
		a, t = ack.get(u.name) or {}, tr.get(u.name) or {}
		open_items = int(a.get("pending") or 0) + int(t.get("due") or 0)
		done = int(a.get("done") or 0) + int(t.get("done") or 0)
		total = open_items + done
		pct = round(done * 100.0 / total, 1) if total else 100.0
		row = {"user": u.name, "full_name": u.full_name, "department": e.get("department"), "designation": e.get("designation"),
			"acks_pending": int(a.get("pending") or 0), "acks_overdue": int(a.get("overdue") or 0), "acks_done": int(a.get("done") or 0),
			"training_due": int(t.get("due") or 0), "training_overdue": int(t.get("overdue") or 0), "training_done": int(t.get("done") or 0),
			"compliance": pct}
		if f.only_gaps and not open_items:
			continue
		rows.append(row)
	rows.sort(key=lambda r: (r["compliance"], -(r["acks_overdue"] + r["training_overdue"])))
	cols = [
		{"fieldname": "user", "label": _("User"), "fieldtype": "Link", "options": "User", "width": 200},
		{"fieldname": "full_name", "label": _("Name"), "fieldtype": "Data", "width": 160},
		{"fieldname": "department", "label": _("Department"), "fieldtype": "Link", "options": "Department", "width": 140},
		{"fieldname": "acks_pending", "label": _("Policies Pending"), "fieldtype": "Int", "width": 110},
		{"fieldname": "acks_overdue", "label": _("Policies Overdue"), "fieldtype": "Int", "width": 110},
		{"fieldname": "training_due", "label": _("Training Due"), "fieldtype": "Int", "width": 100},
		{"fieldname": "training_overdue", "label": _("Training Overdue"), "fieldtype": "Int", "width": 110},
		{"fieldname": "training_done", "label": _("Training Done"), "fieldtype": "Int", "width": 100},
		{"fieldname": "compliance", "label": _("Compliance %"), "fieldtype": "Percent", "width": 110},
	]
	n = len(rows) or 1
	summary = [{"label": _("Staff"), "value": len(rows), "indicator": "blue"},
		{"label": _("Fully compliant"), "value": sum(1 for r in rows if r["compliance"] == 100), "indicator": "green"},
		{"label": _("With overdue items"), "value": sum(1 for r in rows if r["acks_overdue"] or r["training_overdue"]), "indicator": "red"},
		{"label": _("Average"), "value": f"{sum(r['compliance'] for r in rows) / n:.1f}%", "indicator": "blue"}]
	return cols, rows, None, None, summary
