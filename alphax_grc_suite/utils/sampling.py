"""Reproducible audit sampling."""

import csv
import io
import random

import frappe
from frappe import _
from frappe.utils import cint

BY_FREQUENCY = {"Annually": 1, "Semi-Annually": 1, "Quarterly": 2, "Monthly": 2, "Weekly": 5, "Daily": 20, "Continuous": 25}


def suggested_size(frequency, population=0):
	population = cint(population)
	if frequency in BY_FREQUENCY:
		n = BY_FREQUENCY[frequency]
	elif population <= 5:
		n = population or 1
	elif population <= 50:
		n = 5
	elif population <= 250:
		n = 15
	else:
		n = 25
	return min(n, population) if population else n


def read_population(file_url):
	from frappe.utils.file_manager import get_file

	_name, content = get_file(file_url)
	if file_url.lower().endswith(".xlsx"):
		from frappe.utils.xlsxutils import read_xlsx_file_from_attached_file

		data = read_xlsx_file_from_attached_file(fcontent=content)
		header = [str(h or "").strip() for h in data[0]]
		return header, [dict(zip(header, ["" if v is None else str(v) for v in r])) for r in data[1:] if any(r)]
	if isinstance(content, bytes):
		content = content.decode("utf-8-sig")
	reader = csv.DictReader(io.StringIO(content))
	return reader.fieldnames or [], [dict(r) for r in reader if any((v or "").strip() for v in r.values())]


def draw(rows, size, seed):
	if not rows:
		frappe.throw(_("The population file has no data rows."))
	size = max(1, min(cint(size), len(rows)))
	return random.Random(seed).sample(range(len(rows)), size)
