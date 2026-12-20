# Copyright (c) 2026, Neotec Integrated Solutions

import math
import re

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_datetime, now_datetime, strip_html


def slugify(text):
	s = re.sub(r"[^\w\s-]", "", (text or "").lower(), flags=re.UNICODE)
	s = re.sub(r"[\s_]+", "-", s).strip("-")
	return s[:80] or "post"


class GRCInsightPost(Document):
	def validate(self):
		if not self.route_slug:
			base = slugify(self.title)
			slug, n = base, 1
			while frappe.db.exists("GRC Insight Post", {"route_slug": slug, "name": ("!=", self.name)}):
				n += 1
				slug = f"{base}-{n}"
			self.route_slug = slug
		else:
			self.route_slug = slugify(self.route_slug)
		if not self.author:
			self.author = frappe.session.user
		if not self.author_name:
			self.author_name = frappe.db.get_value("User", self.author, "full_name") or __import__("alphax_grc_suite.utils.brand", fromlist=["brand"]).brand().name
		words = len(re.sub(r"<[^>]+>", " ", self.content or "").split())
		self.reading_minutes = max(1, math.ceil(words / 200))
		if self.status == "Scheduled":
			if not self.publish_on:
				frappe.throw(_("Set Publish On for a scheduled post."))
			if get_datetime(self.publish_on) <= now_datetime():
				self.status = "Published"
		if self.status == "Published" and not self.published_on:
			self.published_on = self.publish_on if self.publish_on and get_datetime(self.publish_on) <= now_datetime() else now_datetime()
		if self.status in ("Draft", "Scheduled"):
			self.published_on = None

	def on_update(self):
		frappe.cache.delete_value("axg_insights_latest")
		try:
			from frappe.website.utils import clear_cache

			clear_cache("grc-insights")
			clear_cache(f"grc-insights/{self.route_slug}")
		except Exception:
			pass

	@frappe.whitelist()
	def publish_now(self):
		self.check_permission("write")
		self.status = "Published"
		self.published_on = now_datetime()
		self.save()
		return self.route_slug


def publish_scheduled():
	"""Hourly: publish scheduled posts whose time has come."""
	for name in frappe.get_all("GRC Insight Post", filters={"status": "Scheduled", "publish_on": ("<=", now_datetime())}, pluck="name"):
		doc = frappe.get_doc("GRC Insight Post", name)
		doc.status = "Published"
		doc.published_on = doc.publish_on
		doc.flags.ignore_permissions = True
		doc.save()
	frappe.db.commit()
