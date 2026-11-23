"""What-if remediation simulator: which fixes buy the most risk reduction for the budget?

Deterministic. It removes the selected open findings and recomputes the exposure index
(sum of finding priority scores) and every framework's readiness score. It does not
predict incidents."""

import json

import frappe
from frappe import _

from alphax_grc_suite.api.cockpit import _readiness
from alphax_grc_suite.utils.permissions import has_app_permission
from alphax_grc_suite.utils.scoring import OPEN_FINDING

COST_ORDER = ["Free", "Under SAR 5k", "Under SAR 25k", "Above SAR 25k"]
EFFORT_ORDER = {"Low": 0, "Medium": 1, "High": 2}
SCENARIOS = {
	"free_quick_wins": ("Free fixes, lowest effort first", ["Free"], 10),
	"under_5k": ("Fixes under SAR 5k", ["Free", "Under SAR 5k"], 15),
	"under_25k": ("Fixes under SAR 25k", ["Free", "Under SAR 5k", "Under SAR 25k"], 25),
	"top_5": ("Five highest-priority findings, any cost", COST_ORDER, 5),
}


def _open():
	return frappe.get_all("GRC Finding", filters={"status": ("in", OPEN_FINDING)},
		fields=["name", "title", "severity", "priority_score", "priority_band", "cost_band", "remediation_effort", "framework"])


def _select(rows, scenario):
	label, costs, limit = SCENARIOS[scenario]
	pool = [r for r in rows if (r.cost_band or "Free") in costs]
	if scenario == "top_5":
		pool.sort(key=lambda r: -(r.priority_score or 0))
	else:
		# value per effort: highest score, then cheapest and easiest
		pool.sort(key=lambda r: (-(r.priority_score or 0) / (1 + EFFORT_ORDER.get(r.remediation_effort, 1)),
			COST_ORDER.index(r.cost_band or "Free")))
	return _(label), pool[:limit]


def _evaluate(rows, chosen):
	names = {r.name for r in chosen}
	before = sum(r.priority_score or 0 for r in rows)
	after = before - sum(r.priority_score or 0 for r in chosen)
	frameworks = []
	for fw in frappe.get_all("GRC Framework", filters={"is_active": 1}, pluck="name"):
		b, a = _readiness(fw)["score"], _readiness(fw, exclude=names)["score"]
		if a != b:
			frameworks.append({"framework": fw, "before": b, "after": a, "gain": round(a - b, 1)})
	return {
		"exposure_before": int(before), "exposure_after": int(after),
		"reduction_pct": round((before - after) * 100.0 / before, 1) if before else 0,
		"open_before": len(rows), "open_after": len(rows) - len(chosen),
		"frameworks": sorted(frameworks, key=lambda x: -x["gain"]),
		"selected": [{"name": r.name, "title": r.title, "score": r.priority_score, "cost": r.cost_band,
			"effort": r.remediation_effort} for r in chosen],
	}


@frappe.whitelist()
def simulate(scenario=None, findings=None):
	if not has_app_permission():
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	rows = _open()
	if findings:
		wanted = set(json.loads(findings) if isinstance(findings, str) else findings)
		return {"scenario": "custom", "label": _("Custom selection"), **_evaluate(rows, [r for r in rows if r.name in wanted])}
	if scenario:
		label, chosen = _select(rows, scenario)
		return {"scenario": scenario, "label": label, **_evaluate(rows, chosen)}
	out = []
	for key in SCENARIOS:
		label, chosen = _select(rows, key)
		res = _evaluate(rows, chosen)
		res.pop("selected")
		out.append({"scenario": key, "label": label, "actions": len(chosen), **res})
	return out
