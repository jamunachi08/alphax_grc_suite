"""CVSS v3.1 base score calculator (FIRST specification formulas)."""

import math

W = {
	"AV": {"N": 0.85, "A": 0.62, "L": 0.55, "P": 0.2},
	"AC": {"L": 0.77, "H": 0.44},
	"UI": {"N": 0.85, "R": 0.62},
	"CIA": {"H": 0.56, "L": 0.22, "N": 0.0},
}
REQUIRED = ("AV", "AC", "PR", "UI", "S", "C", "I", "A")


def _roundup(x):
	i = int(round(x * 100000))
	return i / 100000.0 if i % 10000 == 0 else (math.floor(i / 10000) + 1) / 10.0


def parse(vector):
	parts = (vector or "").strip().split("/")
	if not parts or not parts[0].startswith("CVSS:3"):
		raise ValueError("Vector must start with CVSS:3.1/ or CVSS:3.0/")
	metrics = dict(p.split(":", 1) for p in parts[1:] if ":" in p)
	missing = [m for m in REQUIRED if m not in metrics]
	if missing:
		raise ValueError("Missing base metrics: " + ", ".join(missing))
	return metrics


def base_score(vector):
	m = parse(vector)
	changed = m["S"] == "C"
	pr = {"N": 0.85, "L": 0.68 if changed else 0.62, "H": 0.5 if changed else 0.27}[m["PR"]]
	c, i, a = (W["CIA"][m[k]] for k in ("C", "I", "A"))
	iss = 1 - (1 - c) * (1 - i) * (1 - a)
	impact = 7.52 * (iss - 0.029) - 3.25 * (iss - 0.02) ** 15 if changed else 6.42 * iss
	exploit = 8.22 * W["AV"][m["AV"]] * W["AC"][m["AC"]] * pr * W["UI"][m["UI"]]
	if impact <= 0:
		return 0.0
	return _roundup(min(1.08 * (impact + exploit), 10)) if changed else _roundup(min(impact + exploit, 10))


def severity(score):
	if score >= 9.0:
		return "Critical"
	if score >= 7.0:
		return "High"
	if score >= 4.0:
		return "Medium"
	return "Low"
