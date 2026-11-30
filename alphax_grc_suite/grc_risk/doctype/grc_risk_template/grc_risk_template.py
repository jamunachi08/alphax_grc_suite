# Copyright (c) 2026, Neotec Integrated Solutions and contributors
# For license information, please see license.txt

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import cint


class GRCRiskTemplate(Document):
	@frappe.whitelist()
	def create_risk(self, risk_owner=None, company=None, department=None):
		frappe.has_permission("GRC Risk", "create", throw=True)
		return new_risk_from_template(self.name, risk_owner, company, department)


def risk_dict(template, owner=None):
	t = frappe.get_doc("GRC Risk Template", template) if isinstance(template, str) else template
	return {
		"doctype": "GRC Risk", "title": t.template_name[:140], "title_ar": t.template_name_ar, "category": t.category,
		"cause": t.cause, "event": t.event, "consequence": t.consequence, "risk_owner": owner or frappe.session.user,
		"inherent_likelihood": t.typical_likelihood, "inherent_impact": t.typical_impact, "treatment": t.treatment,
		"treatment_notes": _("Suggested KRI: {0}").format(t.suggested_kri) if t.suggested_kri else None,
		"source_template": t.name, "controls": [{"control": c.control} for c in t.suggested_controls
			if frappe.db.get_value("GRC Control", c.control, "status") != "Retired"],
	}


@frappe.whitelist()
def new_risk_from_template(template, risk_owner=None, company=None, department=None):
	frappe.has_permission("GRC Risk", "create", throw=True)
	t = frappe.get_doc("GRC Risk Template", template)
	if not t.is_active:
		frappe.throw(_("This library entry is inactive."))
	if not (t.typical_likelihood and t.typical_impact):
		frappe.throw(_("Set a typical likelihood and impact on the library entry first."))
	d = risk_dict(t, risk_owner)
	d.update({"company": company, "department": department})
	risk = frappe.get_doc(d).insert()
	frappe.db.set_value("GRC Risk Template", t.name, "times_used", cint(t.times_used) + 1, update_modified=False)
	return risk.name
