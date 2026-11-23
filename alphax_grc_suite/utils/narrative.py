"""Control narrative maturity (0-5) using the who / what / how / when / where / evidence test.
Deterministic keyword heuristics in English and Arabic; it measures documentation quality,
not whether the control is strong enough."""

import re

CHECKS = [
	("who", r"\b(owner|manager|administrator|admin|team|officer|analyst|engineer|committee|department|ciso|cio|dpo|lead|custodian|auditor)\b|مدير|فريق|مسؤول|لجنة|إدارة",
		"Name the roles that perform and oversee the control (not just 'the organisation')."),
	("how", r"\b(configured|enforced|automat\w*|system|tool|via|using|workflow|script|siem|edr|mfa|erpnext|active directory|entra|firewall|ticket\w*|approval)\b|نظام|أداة|آلي",
		"Describe the mechanism: which system, tool, configuration or workflow enforces it."),
	("when", r"\b(daily|weekly|monthly|quarterly|annual\w*|yearly|each|every|within \d+|continuous\w*|real[- ]time|upon|before|after)\b|يومي|أسبوعي|شهري|ربع سنوي|سنوي|كل",
		"State the frequency or trigger (e.g. 'quarterly', 'within 24 hours of termination')."),
	("where", r"\b(all (users|systems|servers|staff|employees|endpoints|applications)|production|environment|in[- ]scope|servers|endpoints|network|cloud|tenant|branch\w*|site\w*)\b|جميع|بيئة|الخوادم",
		"Define the scope: which systems, users, sites or environments are covered."),
	("evidence", r"\b(log\w*|record\w*|report\w*|screenshot\w*|minutes|evidence|sign[- ]off|attest\w*|export\w*|retained|archived)\b|سجل|تقرير|محضر|دليل",
		"Say what evidence is produced and where it is kept."),
]


def score(narrative, owner=None):
	text = (narrative or "").strip()
	if not text:
		return 0, ["Write an implementation narrative: who, what, how, when, where and evidence."]
	low = text.lower()
	hits, gaps = 0, []
	if len(text) >= 150:
		hits += 1
	else:
		gaps.append("Expand the description of what is actually done (at least a few sentences).")
	for key, pattern, advice in CHECKS:
		if re.search(pattern, low) or (key == "who" and owner and re.search(r"\b(owner|responsible)\b", low)):
			hits += 1
		else:
			gaps.append(advice)
	value = 1 + (hits * 4) // 6
	if value == 5 and len(text) < 300:
		value = 4
		gaps.append("For level 5, add metrics or review results that show the control is measured and improved.")
	return value, gaps
