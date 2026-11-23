"""Cyber risk quantification: FAIR factors + Monte Carlo simulation.

Frequency: TEF = contact frequency x probability of action.
Vulnerability = P(threat capability > resistance strength), both modelled as normal
distributions around their rated values (sd 0.15) -> Phi((tc - rs) / (0.15*sqrt 2)).
LEF = TEF x vulnerability.
Each simulated year draws a Poisson number of loss events (mean LEF) and a PERT
(min / most likely / max) loss for each event. Seeded, so the same inputs give
the same answer.
"""

import hashlib
import math
import random

LEVEL = {"Very Low": 0.10, "Low": 0.30, "Medium": 0.50, "High": 0.75, "Very High": 0.95}
SD = 0.15
MAX_DRAWS = 2_000_000


def strength_label(effectiveness_pct):
	e = (effectiveness_pct or 0) / 100.0
	return "Very High" if e >= 0.8 else "High" if e >= 0.6 else "Medium" if e >= 0.4 else "Low" if e >= 0.2 else "Very Low"


def vulnerability(threat_capability, resistance):
	"""resistance: label or fraction 0-1."""
	tc = LEVEL.get(threat_capability, 0.5)
	rs = LEVEL.get(resistance, 0.5) if isinstance(resistance, str) else float(resistance)
	p = 0.5 * (1 + math.erf((tc - rs) / (SD * math.sqrt(2) * math.sqrt(2))))
	return min(0.99, max(0.01, p))


def _poisson(rng, lam):
	if lam <= 0:
		return 0
	if lam > 30:
		return max(0, int(round(rng.gauss(lam, math.sqrt(lam)))))
	limit, k, prod = math.exp(-lam), 0, rng.random()
	while prod > limit:
		k += 1
		prod *= rng.random()
	return k


def _pert(rng, lo, ml, hi):
	if hi <= lo:
		return lo
	ml = min(max(ml, lo), hi)
	a = 1 + 4 * (ml - lo) / (hi - lo)
	b = 1 + 4 * (hi - ml) / (hi - lo)
	return lo + rng.betavariate(a, b) * (hi - lo)


def _seed(*parts):
	return int(hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()[:12], 16)


def simulate(lef, lo, ml, hi, iterations=10000, seed_key=""):
	iterations = max(500, min(int(iterations or 10000), 50000))
	if lef > 0:
		iterations = max(500, min(iterations, int(MAX_DRAWS / max(1.0, lef))))
	rng = random.Random(_seed(seed_key, lo, ml, hi, iterations))
	years = []
	for _i in range(iterations):
		n = _poisson(rng, lef)
		years.append(sum(_pert(rng, lo, ml, hi) for _k in range(n)))
	years.sort()

	def pct(q):
		return years[min(len(years) - 1, int(q * len(years)))]

	mean = sum(years) / len(years)
	top = years[-1] or 1
	points = []
	for i in range(21):
		threshold = top * i / 20
		exceed = sum(1 for y in years if y > threshold) / len(years)
		points.append([round(threshold, 2), round(exceed, 4)])
	return {
		"iterations": iterations, "mean": round(mean, 2), "p50": round(pct(0.5), 2), "p90": round(pct(0.9), 2),
		"p95": round(pct(0.95), 2), "annual_probability": round((1 - math.exp(-lef)) * 100, 2), "exceedance": points,
	}
