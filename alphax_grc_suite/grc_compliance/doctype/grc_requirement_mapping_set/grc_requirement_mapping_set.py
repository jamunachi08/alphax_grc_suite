# Copyright (c) 2026, Neotec Integrated Solutions

import csv
import io

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import now_datetime

# How a source result carries to the target requirement, by relationship.
# Equal / Superset: the source fully covers the target. Subset / Intersect: only partly.
FULL = ("Equal", "Superset")
PARTIAL = ("Subset", "Intersect")
RANK = {"Not Assessed": 0, "Not Implemented": 1, "Partially Implemented": 2, "Implemented": 3}


class GRCRequirementMappingSet(Document):
	def validate(self):
		if self.source_framework == self.target_framework:
			frappe.throw(_("Source and target frameworks must be different."))
		src = self._framework_reqs(self.source_framework)
		tgt = self._framework_reqs(self.target_framework)
		seen = set()
		for row in self.mappings:
			if row.source_requirement not in src:
				frappe.throw(_("Row {0}: {1} is not a requirement of {2}.").format(row.idx, row.source_requirement, self.source_framework))
			if row.target_requirement not in tgt:
				frappe.throw(_("Row {0}: {1} is not a requirement of {2}.").format(row.idx, row.target_requirement, self.target_framework))
			key = (row.source_requirement, row.target_requirement)
			if key in seen:
				frappe.throw(_("Row {0}: this pair is mapped twice.").format(row.idx))
			seen.add(key)
		mapped = {r.target_requirement for r in self.mappings if r.relationship != "Not Related"}
		total = len([1 for r in tgt.values() if not r])
		self.mapped_targets = len(mapped)
		self.coverage_pct = round(len(mapped) * 100.0 / total, 1) if total else 0

	@staticmethod
	def _framework_reqs(framework):
		return dict(frappe.get_all("GRC Requirement", filters={"framework": framework}, fields=["name", "is_group"], as_list=1))

	@frappe.whitelist()
	def suggest_from_controls(self):
		"""Propose Intersect mappings between requirements that share a mapped control. A reviewer then confirms
		the relationship (Equal, Subset…) and writes the rationale."""
		self.check_permission("write")
		rows = frappe.db.sql(
			"""select s.requirement src, t.requirement tgt, count(distinct s.parent) shared
			from `tabGRC Control Mapping` s join `tabGRC Control Mapping` t
				on t.parent = s.parent and t.parenttype = 'GRC Control'
			where s.parenttype = 'GRC Control' and s.framework = %s and t.framework = %s
			group by s.requirement, t.requirement""",
			(self.source_framework, self.target_framework), as_dict=True)
		have = {(r.source_requirement, r.target_requirement) for r in self.mappings}
		added = 0
		for r in rows:
			if not (r.src and r.tgt) or (r.src, r.tgt) in have:
				continue
			self.append("mappings", {"source_requirement": r.src, "target_requirement": r.tgt, "relationship": "Intersect",
				"origin": "Suggested from shared controls",
				"rationale": _("{0} shared control(s); confirm the relationship.").format(r.shared)})
			added += 1
		self.save()
		return added

	@frappe.whitelist()
	def import_csv(self, file_url, replace=0):
		"""Columns: source_ref, target_ref, relationship, strength (optional), rationale (optional)."""
		self.check_permission("write")
		content = frappe.get_doc("File", {"file_url": file_url}).get_content()
		if isinstance(content, bytes):
			content = content.decode("utf-8-sig")
		src = _by_ref(self.source_framework)
		tgt = _by_ref(self.target_framework)
		if frappe.utils.cint(replace):
			self.set("mappings", [])
		have = {(r.source_requirement, r.target_requirement) for r in self.mappings}
		added, skipped = 0, []
		for i, row in enumerate(csv.DictReader(io.StringIO(content)), start=2):
			row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items()}
			s, t = src.get(row.get("source_ref")), tgt.get(row.get("target_ref"))
			rel = (row.get("relationship") or "Equal").title()
			if not s or not t or rel not in ("Equal", "Subset", "Superset", "Intersect", "Not Related"):
				skipped.append(i)
				continue
			if (s, t) in have:
				continue
			self.append("mappings", {"source_requirement": s, "target_requirement": t, "relationship": rel, "origin": "Imported",
				"strength": frappe.utils.cint(row.get("strength")) or None, "rationale": row.get("rationale")})
			have.add((s, t))
			added += 1
		self.save()
		return {"added": added, "skipped_lines": skipped[:50], "skipped": len(skipped)}

	@frappe.whitelist()
	def project(self, source_assessment, target_assessment=None, overwrite=0):
		"""Carry results from an assessment of the source framework onto an assessment of the target framework."""
		self.check_permission("read")
		src = frappe.get_doc("GRC Assessment", source_assessment)
		src.check_permission("read")
		if src.framework != self.source_framework:
			frappe.throw(_("{0} is an assessment of {1}, not {2}.").format(src.name, src.framework, self.source_framework))
		if target_assessment:
			tgt = frappe.get_doc("GRC Assessment", target_assessment)
			if tgt.framework != self.target_framework:
				frappe.throw(_("The target assessment must be for {0}.").format(self.target_framework))
		else:
			tgt = frappe.get_doc({"doctype": "GRC Assessment", "framework": self.target_framework, "company": src.company,
				"client": src.client, "assessment_type": src.assessment_type, "lead_assessor": src.lead_assessor, "status": "In Progress",
				"title": _("{0} (projected from {1})").format(self.target_framework, src.title or src.name)})
			tgt.insert()
			tgt.load_requirements(prefill=0)
			tgt.reload()
		tgt.check_permission("write")
		result = project_results(self, src, tgt, frappe.utils.cint(overwrite))
		tgt.save()
		self.db_set({"last_projected_on": now_datetime(),
			"last_projection": _("{0} → {1}: {2} requirement(s) updated, {3} kept, {4} with no mapping").format(
				src.name, tgt.name, result["updated"], result["kept"], result["unmapped"])}, notify=True)
		result["target_assessment"] = tgt.name
		return result


def _by_ref(framework):
	return {r.ref_id: r.name for r in frappe.get_all("GRC Requirement", filters={"framework": framework}, fields=["name", "ref_id"]) if r.ref_id}


def project_status(contributions):
	"""contributions: list of (relationship, source_status). Returns (status, notes) or (None, None)."""
	best = None
	for rel, status in contributions:
		if rel == "Not Related" or status in (None, "", "Not Assessed", "Not Applicable"):
			continue
		if rel in FULL:
			cand = status  # full coverage carries the source result as is
		elif status in ("Implemented", "Partially Implemented"):
			cand = "Partially Implemented"  # partial coverage can only prove part of the target
		else:
			cand = None  # a partial gap does not prove the whole target is missing
		if cand and (best is None or RANK[cand] > RANK[best]):
			best = cand
	return best


def project_results(mapping_set, src, tgt, overwrite=0):
	src_status = {r.requirement: r for r in src.items}
	contrib = {}
	pairs = [(m.source_requirement, m.target_requirement, m.relationship) for m in mapping_set.mappings]
	if mapping_set.bidirectional:
		flip = {"Subset": "Superset", "Superset": "Subset"}
		pairs += [(t, s, flip.get(rel, rel)) for s, t, rel in list(pairs)]
	for s, t, rel in pairs:
		row = src_status.get(s)
		if row:
			contrib.setdefault(t, []).append((rel, row.status, row.ref_id or s))
	updated = kept = unmapped = 0
	for item in tgt.items:
		c = contrib.get(item.requirement)
		if not c:
			unmapped += 1
			continue
		status = project_status([(rel, st) for rel, st, _ref in c])
		if not status:
			continue
		if item.status not in (None, "", "Not Assessed") and not overwrite:
			kept += 1
			continue
		item.status = status
		refs = ", ".join(f"{ref} ({rel}: {st})" for rel, st, ref in c if st)
		item.projected_from = f"{src.name}: {refs}"[:1000]
		if status != "Implemented" and not (item.justification or "").strip():
			item.justification = _("Projected from {0} via {1}; confirm the remaining scope.").format(src.name, mapping_set.name)
		updated += 1
	return {"updated": updated, "kept": kept, "unmapped": unmapped}
