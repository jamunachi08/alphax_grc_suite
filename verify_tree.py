"""Structural guard for AlphaX GRC Suite. Run before every release:
	python3 -I verify_tree.py
Fails (exit 1) on anything that commonly breaks `bench install-app` / migrate."""
import ast
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
APP = "alphax_grc_suite"
PKG = os.path.join(ROOT, APP)
CORE_LINKS = {"Holiday List", "Email Account", "Print Format", "Letter Head", "Designation", "Cost Center", "Project", "Task", "Social Login Key", "User", "Role", "Company", "Department", "DocType", "Country", "Supplier", "Asset", "Employee", "File", "Currency", "Customer"}
errors = []


def err(msg):
	errors.append(msg)


def scrub(s):
	return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")


modules = [m.strip() for m in open(os.path.join(PKG, "modules.txt")).read().splitlines() if m.strip()]
doctypes = {}
for mod in modules:
	mdir = os.path.join(PKG, scrub(mod))
	if not os.path.isfile(os.path.join(mdir, "__init__.py")):
		err(f"module {mod}: missing __init__.py")
	ddir = os.path.join(mdir, "doctype")
	if not os.path.isdir(ddir):
		continue
	for name in sorted(os.listdir(ddir)):
		p = os.path.join(ddir, name)
		if not os.path.isdir(p) or name.startswith("__"):
			continue
		for f in ("__init__.py", f"{name}.py", f"{name}.json"):
			if not os.path.isfile(os.path.join(p, f)):
				err(f"{mod}/{name}: missing {f}")
		try:
			d = json.load(open(os.path.join(p, f"{name}.json")))
		except Exception as e:
			err(f"{name}.json invalid: {e}")
			continue
		if scrub(d["name"]) != name:
			err(f"{name}: folder does not match doctype name {d['name']}")
		if d.get("module") != mod:
			err(f"{d['name']}: module {d.get('module')} != folder module {mod}")
		doctypes[d["name"]] = d
		src = open(os.path.join(p, f"{name}.py")).read()
		cls = d["name"].replace(" ", "")
		if f"class {cls}(" not in src:
			err(f"{d['name']}: controller class {cls} not found")
		try:
			ast.parse(src)
		except SyntaxError as e:
			err(f"{name}.py syntax: {e}")

for name, d in doctypes.items():
	fns = [f["fieldname"] for f in d["fields"]]
	if len(fns) != len(set(fns)):
		err(f"{name}: duplicate fieldnames")
	if d.get("field_order") != fns:
		err(f"{name}: field_order out of sync")
	for f in d["fields"]:
		if f["fieldtype"] in ("Link", "Table", "Table MultiSelect"):
			tgt = f.get("options")
			if not tgt:
				err(f"{name}.{f['fieldname']}: {f['fieldtype']} without options")
			elif tgt not in doctypes and tgt not in CORE_LINKS:
				err(f"{name}.{f['fieldname']}: unknown target {tgt}")
			if f["fieldtype"] == "Table" and tgt in doctypes and not doctypes[tgt].get("istable"):
				err(f"{name}.{f['fieldname']}: {tgt} is not a child table")
		if f["fieldtype"] == "Dynamic Link" and f.get("options") not in fns:
			err(f"{name}.{f['fieldname']}: dynamic link source {f.get('options')} missing")
		if f.get("fetch_from"):
			src_field = f["fetch_from"].split(".")[0]
			if src_field not in fns:
				err(f"{name}.{f['fieldname']}: fetch_from source {src_field} missing")
		if f["fieldtype"] == "Select" and f.get("default") and f.get("options"):
			if f["default"] not in f["options"].split("\n"):
				err(f"{name}.{f['fieldname']}: default '{f['default']}' not in options")
		if len(f["fieldname"]) > 64:
			err(f"{name}.{f['fieldname']}: fieldname too long")
	if d.get("title_field") and d["title_field"] not in fns:
		err(f"{name}: title_field {d['title_field']} missing")
	an = d.get("autoname") or ""
	if an.startswith("field:") and an[6:] not in fns:
		err(f"{name}: autoname field {an[6:]} missing")
	for token in re.findall(r"\{(\w+)\}", an):
		if not token.startswith("#") and token not in fns and token not in ("YYYY", "YY", "MM", "DD", "FY") and not re.fullmatch(r"#+", token):
			err(f"{name}: autoname token {token} missing")
	if d.get("sort_field") not in fns + ["modified", "creation", "name"]:
		err(f"{name}: sort_field {d.get('sort_field')} missing")
	if not d.get("istable") and not d.get("permissions"):
		err(f"{name}: no permissions")

# fetch_from targets exist on the linked doctype
for name, d in doctypes.items():
	fmap = {f["fieldname"]: f for f in d["fields"]}
	for f in d["fields"]:
		ff = f.get("fetch_from")
		if not ff or "." not in ff:
			continue
		src, tgt = ff.split(".", 1)
		link = fmap.get(src, {}).get("options")
		if link in doctypes and tgt not in {x["fieldname"] for x in doctypes[link]["fields"]} | {"name", "owner"}:
			err(f"{name}.{f['fieldname']}: fetch_from target {link}.{tgt} missing")

# methods called from JS / python strings resolve to whitelisted functions
import glob as _glob
for path in _glob.glob(os.path.join(PKG, "**", "*.js"), recursive=True):
	for dotted in set(re.findall(r'["\'](alphax_grc_suite\.[\w\.]+\.[a-z_]+)["\']', open(path).read())):
		if dotted.endswith("."):
			continue
		mod, _, fn = dotted.rpartition(".")
		py = os.path.join(ROOT, *mod.split(".")) + ".py"
		if not os.path.isfile(py):
			if os.path.isdir(os.path.join(ROOT, *dotted.split("."))):
				continue
			err(f"{os.path.relpath(path, ROOT)}: module for {dotted} not found")
			continue
		src = open(py).read()
		if not re.search(rf"@frappe\.whitelist\([^)]*\)\s*\ndef {fn}\(", src):
			err(f"{os.path.relpath(path, ROOT)}: {dotted} is not a whitelisted function")
for path in _glob.glob(os.path.join(PKG, "**", "*.js"), recursive=True):
	js_src = open(path).read()
	for var, prefix in set(re.findall(r'const (\w+) = "(alphax_grc_suite\.[\w\.]+)\.";', js_src)):
		py = os.path.join(ROOT, *prefix.split(".")) + ".py"
		if not os.path.isfile(py):
			err(f"{os.path.relpath(path, ROOT)}: module {prefix} not found")
			continue
		src = open(py).read()
		for fn in set(re.findall(rf'\b{var} \+ "(\w+)"', js_src)):
			if not re.search(rf"@frappe\.whitelist\([^)]*\)\s*\ndef {fn}\(", src):
				err(f"{os.path.relpath(path, ROOT)}: {prefix}.{fn} is not a whitelisted function")
	for fn in set(re.findall(r'frm\.call\("(\w+)"', js_src)):
		ctl = path[:-3] + ".py"
		if os.path.isfile(ctl) and not re.search(rf"@frappe\.whitelist\([^)]*\)\s*\n\s*def {fn}\(", open(ctl).read()):
			err(f"{os.path.relpath(path, ROOT)}: frm.call {fn} is not a whitelisted controller method")

# hooks references resolve to real functions
hooks_src = open(os.path.join(PKG, "hooks.py")).read()
for dotted in set(re.findall(r'"(alphax_grc_suite\.[\w\.]+)"', hooks_src)):
	if dotted.endswith((".js", ".css")) or "/" in dotted:
		continue
	mod, _, fn = dotted.rpartition(".")
	path = os.path.join(ROOT, *mod.split(".")) + ".py"
	if not os.path.isfile(path):
		err(f"hooks: module for {dotted} not found")
		continue
	if not re.search(rf"^def {fn}\(", open(path).read(), re.M):
		err(f"hooks: function {fn} not in {path}")

# every python file parses
for dirpath, _d, files in os.walk(PKG):
	for f in files:
		if f.endswith(".py"):
			try:
				ast.parse(open(os.path.join(dirpath, f)).read())
			except SyntaxError as e:
				err(f"{f}: {e}")
		if f.endswith(".json"):
			try:
				json.load(open(os.path.join(dirpath, f)))
			except Exception as e:
				err(f"{f}: invalid JSON {e}")

# no stray runtime or secret files in the release
FORBIDDEN = (".rdb", ".sqlite", ".sqlite3", ".db", ".log", ".pyc", ".env", ".pem", ".key", ".p12", ".pfx")
for dirpath, dirs, files in os.walk(ROOT):
	dirs[:] = [d for d in dirs if d not in (".git", "node_modules")]
	for f in files:
		if f.endswith(FORBIDDEN) or f in ("site_config.json", "common_site_config.json"):
			err(f"stray file in release: {os.path.relpath(os.path.join(dirpath, f), ROOT)}")

# reports have py + js + json
for dirpath, dirs, files in os.walk(PKG):
	if os.path.basename(os.path.dirname(dirpath)) == "report":
		n = os.path.basename(dirpath)
		for ext in (".py", ".js", ".json"):
			if n + ext not in files:
				err(f"report {n}: missing {ext}")

if errors:
	print("verify_tree: FAILED")
	for e in errors:
		print("  -", e)
	sys.exit(1)
print(f"verify_tree: OK — {len(doctypes)} doctypes, {len(modules)} modules")


def check_workspace_links():
	"""Every DocType, Report, Page and Workspace link inside the app's workspaces and sidebars must point to something
	the app defines (GRC targets) or to a known Frappe/ERP target."""
	import glob, json, os
	base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "alphax_grc_suite")
	own = {"DocType": set(), "Report": set(), "Page": set(), "Workspace": set()}
	for kind, pat in (("DocType", "doctype"), ("Report", "report"), ("Page", "page"), ("Workspace", "workspace")):
		for p in glob.glob(f"{base}/*/{pat}/*/*.json"):
			own[kind].add(json.load(open(p)).get("name"))
	# AlphaX Trust is an optional separate app: its links are removed on migrate where it is not installed
	optional = {"Trust Questionnaire", "Trust Answer", "Trust Access Request", "Trust Document", "Trust Certification",
		"Trust Center Settings", "AlphaX Trust"}
	external_ok = {"Workspace": {"Home", "Accounting", "Buying", "Selling", "Stock", "HR", "Projects", "Assets", "CRM", "Website", "Users"}}
	bad = []
	def chk(src, kind, to):
		if kind not in own or not to:
			return
		if to in own[kind] or to in external_ok.get(kind, set()) or to in optional:
			return
		if kind == "Workspace" or to.startswith("GRC ") or to.startswith("grc-") or to.startswith("Trust "):
			bad.append(f"{os.path.relpath(src, base)}: {kind} '{to}' does not exist")
	for p in glob.glob(f"{base}/*/workspace/*/*.json"):
		w = json.load(open(p))
		for l in w.get("links", []):
			if l.get("type") == "Link":
				chk(p, l.get("link_type"), l.get("link_to"))
		for sc in w.get("shortcuts", []):
			chk(p, sc.get("type"), sc.get("link_to"))
	for p in glob.glob(f"{base}/*/sidebar/*/*.json"):
		for i in json.load(open(p)).get("items", []):
			if i.get("type") == "Link":
				chk(p, i.get("link_type"), i.get("link_to"))
	return sorted(set(bad))


_bad_links = check_workspace_links()
if _bad_links:
	print("verify_tree: BROKEN WORKSPACE LINKS")
	for b in _bad_links:
		print("  ", b)
	raise SystemExit(1)
