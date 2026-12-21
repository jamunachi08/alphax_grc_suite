# Copyright (c) 2026, Neotec Integrated Solutions
"""Fit context into the model's budget without cutting a record in half. Pure Python.

1. Lists of records with the same keys are sent as {"columns": [...], "rows": [[...]]}: the same data, far fewer characters.
2. If it is still too long, the largest list keeps its first rows and says how many were left out, so the model knows the
   data is partial instead of reading a broken half-record.
3. Plain character cutting is the last resort, on a line boundary.
"""

import json


def _dump(obj):
	return json.dumps(obj, ensure_ascii=False, default=str, separators=(",", ":"))


def tabulate(obj):
	if isinstance(obj, list) and len(obj) >= 3 and all(isinstance(r, dict) for r in obj):
		cols = []
		for r in obj:
			for k in r:
				if k not in cols:
					cols.append(k)
		if len(cols) <= 40:
			return {"columns": cols, "rows": [[tabulate(r.get(c)) for c in cols] for r in obj], "row_count": len(obj)}
	if isinstance(obj, list):
		return [tabulate(x) for x in obj]
	if isinstance(obj, dict):
		return {k: tabulate(v) for k, v in obj.items()}
	return obj


def _largest_list(obj, path=()):
	best = (0, None)
	if isinstance(obj, list):
		best = (len(obj), path)
		items = enumerate(obj)
	elif isinstance(obj, dict):
		items = obj.items()
	else:
		return best
	for k, v in items:
		cand = _largest_list(v, path + (k,))
		if cand[0] > best[0]:
			best = cand
	return best


def _get(obj, path):
	for k in path:
		obj = obj[k]
	return obj


def _set(obj, path, value):
	if not path:
		return value
	_get(obj, path[:-1])[path[-1]] = value
	return obj


def fit(value, limit):
	"""Return a string of at most `limit` characters representing `value` as faithfully as possible."""
	if isinstance(value, str):
		if len(value) <= limit:
			return value
		cut = value.rfind("\n", 0, limit - 60)
		cut = cut if cut > limit // 2 else limit - 60
		return value[:cut] + f"\n[... {len(value) - cut} more characters not shown]"
	data = tabulate(value)
	text = _dump(data)
	if len(text) <= limit:
		return text
	for _ in range(12):
		n, path = _largest_list(data)
		if not path and not isinstance(data, list) or n < 2:
			break
		target = _get(data, path) if path else data
		# a tabulated list keeps its rows under "rows"
		keep = max(1, int(n * limit / max(len(text), 1) * 0.8))
		if keep >= n:
			keep = n - 1
		trimmed = target[:keep] + [f"[{n - keep} more rows not shown: narrow the request or summarise]"]
		data = _set(data, path, trimmed) if path else trimmed
		text = _dump(data)
		if len(text) <= limit:
			return text
	return fit(text, limit)
