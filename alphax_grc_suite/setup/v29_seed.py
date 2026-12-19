# Copyright (c) 2026, Neotec Integrated Solutions
"""2.9 seed: KSA regulators and supervisors, and concurrence templates for banking and financial services.
Idempotent: existing records are never overwritten."""

import frappe

REGULATORS = [
	("SAMA", "Saudi Central Bank", "البنك المركزي السعودي", "Supervisor", "Banking, payments, finance companies, insurance (prudential)", "https://www.sama.gov.sa"),
	("CMA", "Capital Market Authority", "هيئة السوق المالية", "Regulator", "Capital markets, listed companies, authorised persons", "https://cma.org.sa"),
	("IA", "Insurance Authority", "هيئة التأمين", "Regulator", "Insurance", "https://www.ia.gov.sa"),
	("NCA", "National Cybersecurity Authority", "الهيئة الوطنية للأمن السيبراني", "Regulator", "Cybersecurity, all sectors", "https://nca.gov.sa"),
	("SDAIA", "Saudi Data and AI Authority", "الهيئة السعودية للبيانات والذكاء الاصطناعي", "Regulator", "Personal data protection, data and AI", "https://sdaia.gov.sa"),
	("SAFIU", "Saudi Arabia Financial Investigation Unit", "الإدارة العامة للتحريات المالية", "Government Authority", "Anti-money laundering and counter-terrorist financing reporting", "https://www.safiu.gov.sa"),
	("ZATCA", "Zakat, Tax and Customs Authority", "هيئة الزكاة والضريبة والجمارك", "Government Authority", "Zakat, tax, e-invoicing, customs", "https://zatca.gov.sa"),
	("CST", "Communications, Space and Technology Commission", "هيئة الاتصالات والفضاء والتقنية", "Regulator", "Telecommunications, cloud, digital services", "https://www.cst.gov.sa"),
	("MC", "Ministry of Commerce", "وزارة التجارة", "Government Authority", "Companies, commercial registration, consumer protection", "https://mc.gov.sa"),
	("SHARIAH", "Shariah Board (internal)", "الهيئة الشرعية (داخلية)", "Internal Body", "Shariah compliance of products and transactions", None),
]

TEMPLATES = [
	("Standard regulatory change", "تغيير تنظيمي اعتيادي", "Policy, process or reporting changes without a system change.",
		[("Compliance", 1), ("Legal", 1), ("Risk Management", 1), ("Business Owner", 1), ("Operations", 1)]),
	("Core banking and technology change", "تغيير في النظام المصرفي الأساسي والتقنية", "Changes to the core banking system, payment channels or other IT systems.",
		[("Compliance", 1), ("Risk Management", 1), ("Information Security", 1), ("IT and Core Banking", 1), ("Operations", 1), ("Internal Control", 0)]),
	("Customer-facing change", "تغيير يمس العملاء", "Changes to products, fees, disclosures, complaints handling or customer communications.",
		[("Compliance", 1), ("Legal", 1), ("Customer Protection", 1), ("Business Owner", 1), ("Marketing and Communications", 1), ("Complaints", 0)]),
	("Shariah-relevant product change", "تغيير منتج ذو صلة بالأحكام الشرعية", "Islamic product structures and contracts that need Shariah approval.",
		[("Compliance", 1), ("Shariah", 1), ("Legal", 1), ("Business Owner", 1), ("Finance", 1)]),
]


def seed_regulators():
	n = 0
	for code, name, ar, kind, sector, site in REGULATORS:
		if frappe.db.exists("GRC Regulator", code):
			continue
		frappe.get_doc({"doctype": "GRC Regulator", "regulator_code": code, "regulator_name": name, "regulator_name_ar": ar,
			"regulator_type": kind, "sector": sector, "website": site, "country": "Saudi Arabia", "active": 1}).insert(ignore_permissions=True)
		n += 1
	return n


def seed_templates():
	n = 0
	for name, ar, desc, rows in TEMPLATES:
		if frappe.db.exists("GRC Concurrence Template", name):
			continue
		frappe.get_doc({"doctype": "GRC Concurrence Template", "template_name": name, "template_name_ar": ar, "description": desc,
			"departments": [{"department": d, "required": r} for d, r in rows]}).insert(ignore_permissions=True)
		n += 1
	return n


def link_watch_regulators():
	"""Regulatory watch items that name a regulator by code get the regulator record linked."""
	if not frappe.db.has_column("GRC Regulatory Change", "regulator_link"):
		return
	for r in frappe.get_all("GRC Regulatory Change", filters={"regulator_link": ["is", "not set"], "regulator": ["is", "set"]}, fields=["name", "regulator"]):
		code = (r.regulator or "").strip().upper().split()[0] if r.regulator else ""
		if code and frappe.db.exists("GRC Regulator", code):
			frappe.db.set_value("GRC Regulatory Change", r.name, "regulator_link", code, update_modified=False)


def seed_all():
	seed_regulators()
	seed_templates()
	link_watch_regulators()
