#!/usr/bin/env python3
"""Check this repository against an Odoo 20 source tree, without a database.

Three silent-failure classes, all of which leave every test green:

* **dashboard fields** - a workbook that names a model or field Odoo no longer
  has renders ``#ERROR`` for the user. The live version of this check is the
  dashboard contract test, which needs 17 modules installed; this one needs only
  the source tree, so it can run on every commit.
* **JS import paths** - ``import {x} from "@web/some/module"`` is resolved by the
  asset bundler at runtime. A path Odoo moved does not fail the install, it
  breaks the bundle in the browser.
* **JS imported names** - worse: a name that no longer exists imports as
  ``undefined``, so the code runs and misbehaves instead of failing.

Odoo 20 declares some core fields with a type annotation
(``country_id: ResCountry = fields.Many2one(...)``), so both ``ast.Assign`` and
``ast.AnnAssign`` are read - a scanner that reads only the first reports
hundreds of fields as missing.

    ODOO20_SRC=E:/o20/src python tools/check_against_core.py

Exit code: 0 when nothing is missing, or when the core tree is not available
(the check skips itself with a notice rather than failing a commit on a machine
that has no Odoo checkout), 1 when something is missing.
"""

import argparse
import ast
import glob
import importlib.util
import json
import os
import re
import sys
import types
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)

FIELD_TYPES = {
    "Char",
    "Text",
    "Html",
    "Boolean",
    "Integer",
    "Float",
    "Monetary",
    "Date",
    "Datetime",
    "Binary",
    "Image",
    "Selection",
    "Reference",
    "Many2one",
    "Many2oneReference",
    "One2many",
    "Many2many",
    "Json",
    "Properties",
    "PropertiesDefinition",
}
# Added by the ORM itself (odoo/orm/models.py, _add_magic_fields), so no class
# body declares them.
MAGIC_FIELDS = {
    "id",
    "display_name",
    "create_uid",
    "create_date",
    "write_uid",
    "write_date",
    "__last_update",
}
BUNDLES = {
    "o-spreadsheet": "addons/spreadsheet/static/src/o_spreadsheet/o_spreadsheet.js",
    "owl": "addons/web/static/lib/owl/owl.js",
}
SKIP_DIRS = {"tests", "migrations", "upgrades", "node_modules"}
VALIDATOR = "addons/spreadsheet/utils/validate_data.py"

FROM_RX = re.compile(r"""(?:import|export)[^;\n]*?from\s+["']([^"']+)["']""")
DYN_RX = re.compile(r"""\bimport\(\s*["']([^"']+)["']\s*\)""")
NAMED_RX = re.compile(r"""import\s*\{([^}]*)\}\s*from\s*["']([^"']+)["']""", re.DOTALL)
EXPORT_DECL_RX = re.compile(
    r"export\s+(?:async\s+)?(?:const|let|var|function|class)\s+([A-Za-z_$][\w$]*)"
)
EXPORT_LIST_RX = re.compile(r"export\s*\{([^}]*)\}")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def our_modules():
    return {d for d in os.listdir(REPO) if d.startswith("spreadsheet_")}


# --------------------------------------------------------------- model index
def _model_decl(node):
    names, parents = [], []
    for stmt in node.body:
        if not isinstance(stmt, ast.Assign):
            continue
        for target in stmt.targets:
            if not isinstance(target, ast.Name):
                continue
            if target.id not in ("_name", "_inherit", "_inherits"):
                continue
            value, found = stmt.value, []
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                found = [value.value]
            elif isinstance(value, (ast.List, ast.Tuple)):
                found = [
                    e.value
                    for e in value.elts
                    if isinstance(e, ast.Constant) and isinstance(e.value, str)
                ]
            elif isinstance(value, ast.Dict):
                found = [
                    k.value
                    for k in value.keys
                    if isinstance(k, ast.Constant) and isinstance(k.value, str)
                ]
            (names if target.id == "_name" else parents).extend(found)
    return names, parents


def _field_decl(node):
    """``x = fields.Y(...)`` and Odoo 20's annotated ``x: T = fields.Y(...)``."""
    out = []
    for stmt in node.body:
        value = getattr(stmt, "value", None)
        if not isinstance(value, ast.Call):
            continue
        if getattr(value.func, "attr", None) not in FIELD_TYPES:
            continue
        if isinstance(stmt, ast.Assign):
            out += [t.id for t in stmt.targets if isinstance(t, ast.Name)]
        elif isinstance(stmt, ast.AnnAssign) and isinstance(stmt.target, ast.Name):
            out.append(stmt.target.id)
    return out


def index_models(roots):
    fields_of = defaultdict(set)
    parents_of = defaultdict(set)
    declared = set()
    for root in roots:
        for path in glob.glob(os.path.join(root, "**", "*.py"), recursive=True):
            if any(os.sep + d + os.sep in path for d in SKIP_DIRS):
                continue
            try:
                tree = ast.parse(read(path))
            except (SyntaxError, UnicodeDecodeError, OSError):
                continue
            for node in ast.walk(tree):
                if not isinstance(node, ast.ClassDef):
                    continue
                names, parents = _model_decl(node)
                if not (names or parents):
                    continue
                declared.update(names)
                for model in names or parents:
                    fields_of[model].update(_field_decl(node))
                for model in names:
                    parents_of[model].update(parents)
    return fields_of, parents_of, declared


def all_fields(model, fields_of, parents_of, seen=None):
    seen = seen or set()
    if model in seen:
        return set()
    seen.add(model)
    out = set(fields_of.get(model, ()))
    for parent in parents_of.get(model, ()):
        out |= all_fields(parent, fields_of, parents_of, seen)
    return out


def load_validator(core):
    """Odoo's own spreadsheet extractors, with the one odoo name they need."""
    stub = types.ModuleType("odoo.tools.view_validation")
    stub.get_domain_value_names = lambda domain: (set(), set())
    saved = sys.modules.get("odoo.tools.view_validation")
    sys.modules.setdefault("odoo", types.ModuleType("odoo"))
    sys.modules.setdefault("odoo.tools", types.ModuleType("odoo.tools"))
    sys.modules["odoo.tools.view_validation"] = stub
    try:
        spec = importlib.util.spec_from_file_location(
            "_validate_data", os.path.join(core, VALIDATOR)
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module
    finally:
        if saved is None:
            sys.modules.pop("odoo.tools.view_validation", None)
        else:
            sys.modules["odoo.tools.view_validation"] = saved


def load_walkers():
    """The dashboard contract's walkers, with the odoo names they need stubbed.

    Odoo's own extractor has a blind spot: ``odoo_charts()`` hands a FIGURE to
    ``odoo_chart()``, whose >= 19.3 branch reads ``definition["dataSource"]`` -
    a key that only exists on a chart definition, so a top-level Odoo chart
    figure in a modern workbook is never looked at (core's own dashboards put
    every Odoo chart inside a carousel, where the right object is passed, which
    is why it goes unnoticed). Our walkers read both shapes, so the fields of
    those charts are collected from them as well.
    """
    stub_tests = types.ModuleType("odoo.tests")
    stub_tests.TransactionCase = type("TransactionCase", (), {})
    stub_eval = types.ModuleType("odoo.tools.safe_eval")
    stub_eval.safe_eval = lambda expr, ctx=None: []
    stub_eval.datetime = types.SimpleNamespace()
    stub_view = types.ModuleType("odoo.tools.view_validation")
    stub_view.get_domain_value_names = lambda domain: (set(), set())
    stubs = {
        "odoo": types.ModuleType("odoo"),
        "odoo.tests": stub_tests,
        "odoo.tools": types.ModuleType("odoo.tools"),
        "odoo.tools.safe_eval": stub_eval,
        "odoo.tools.view_validation": stub_view,
    }
    saved = {name: sys.modules.get(name) for name in stubs}
    try:
        sys.modules.update(stubs)
        spec = importlib.util.spec_from_file_location(
            "_dashboard_contract",
            os.path.join(REPO, "spreadsheet_dashboard_oca/tests/common.py"),
        )
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.DashboardDataCase()
    finally:
        for name, previous in saved.items():
            if previous is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous


def fields_our_walkers_see(case, data):
    """{model: {field}} from every data source the contract recognises."""
    out = defaultdict(set)
    for label, model, definition in case._data_sources(data):
        try:
            measures, groupbys, _domain = case._source_parts(label, definition)
        except Exception as exc:  # noqa: BLE001 - check_workbooks.py reports these
            print(
                f"  note: {label} is unreadable here ({type(exc).__name__}: {exc}); "
                f"check_workbooks.py is the hook that fails on it"
            )
            continue
        for spec in list(measures) + list(groupbys):
            if isinstance(spec, str) and spec and spec != "__count":
                out[model].add(spec)
        for matching in (definition.get("fieldMatching") or {}).values():
            chain = (matching or {}).get("chain")
            if chain:
                out[model].add(chain)
    return out


def check_dashboard_fields(core, problems):
    validate = load_validator(core)
    roots = [os.path.join(core, "odoo/addons"), os.path.join(core, "addons")]
    roots += [os.path.join(REPO, m) for m in our_modules()]
    fields_of, parents_of, declared = index_models(roots)
    case = load_walkers()
    checked = 0
    for path in sorted(
        glob.glob(os.path.join(REPO, "spreadsheet_*/data/files/*.json"))
    ):
        rel = os.path.relpath(path, REPO).replace(os.sep, "/")
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
        try:
            used = validate.fields_in_spreadsheet(data)
        except Exception as exc:  # noqa: BLE001 - report it, never abort the sweep
            problems.append(
                f"{rel}: Odoo 20 cannot read this workbook "
                f"({type(exc).__name__}: {exc})"
            )
            continue
        used = {model: set(names) for model, names in used.items()}
        for model, names in fields_our_walkers_see(case, data).items():
            used.setdefault(model, set()).update(names)
        for model, names in sorted(used.items()):
            if model not in fields_of and model not in declared:
                problems.append(f"{rel}: model {model!r} does not exist")
                continue
            known = all_fields(model, fields_of, parents_of) | MAGIC_FIELDS
            for name in sorted(names):
                checked += 1
                if name.split(".")[0].split(":")[0] not in known:
                    problems.append(f"{rel}: {model}.{name} does not exist")
    return checked


# ------------------------------------------------------------------ JS checks
def _addon_dirs(core, addon):
    for base in ("odoo/addons", "addons"):
        path = os.path.join(core, base, addon)
        if os.path.isdir(path):
            yield path


def js_target(core, spec):
    """The file an ``@addon/path`` specifier points at, or None."""
    addon, _, rest = spec[1:].partition("/")
    for directory in _addon_dirs(core, addon):
        src = os.path.join(directory, "static/src", rest)
        for candidate in (
            src + ".js",
            os.path.join(src, "index.js"),
            src + ".xml",
            os.path.join(directory, "static/tests", rest) + ".js",
            os.path.join(directory, "static/lib", rest) + ".js",
        ):
            if os.path.exists(candidate):
                return candidate
        if os.path.isdir(src):
            return src
    return None


def js_exports(path):
    if os.path.isdir(path):
        return {"*"}
    src = read(path)
    names = set(EXPORT_DECL_RX.findall(src))
    for match in EXPORT_LIST_RX.findall(src):
        for part in match.split(","):
            if part.strip():
                names.add(part.split(" as ")[-1].strip())
    if re.search(r"export\s+\*\s+from", src):
        names.add("*")
    return names


def check_js_paths(core, rel, src, ours, problems):
    """Every ``@addon/path`` our JS imports must resolve to a file Odoo ships."""
    seen = 0
    for spec in sorted(set(FROM_RX.findall(src)) | set(DYN_RX.findall(src))):
        if not spec.startswith("@") or spec.startswith("@odoo/"):
            continue
        if spec[1:].split("/")[0] in ours:
            continue
        seen += 1
        if js_target(core, spec) is None:
            problems.append(f"{rel}: import path {spec} does not exist in Odoo 20")
    return seen


def check_js_names(core, rel, src, ours, bundles, cache, problems):
    """Every name we import must still be exported there, or be in a bundle."""
    seen = 0
    for raw, spec in NAMED_RX.findall(src):
        imported = [
            n.strip().split(" as ")[0].strip() for n in raw.split(",") if n.strip()
        ]
        if spec in ("@odoo/o-spreadsheet", "@odoo/owl"):
            label = "o-spreadsheet" if "o-spreadsheet" in spec else "owl"
            if not bundles.get(label):
                continue
            for name in imported:
                seen += 1
                if not re.search(rf"\b{re.escape(name)}\b", bundles[label]):
                    problems.append(f"{rel}: {name} is not in the {label} bundle")
            continue
        if not spec.startswith("@") or spec[1:].split("/")[0] in ours:
            continue
        target = js_target(core, spec)
        if target is None:
            continue
        if target not in cache:
            cache[target] = js_exports(target)
        if "*" in cache[target]:
            continue
        for name in imported:
            seen += 1
            if name not in cache[target]:
                problems.append(f"{rel}: {name} is no longer exported by {spec}")
    return seen


def check_js(core, problems):
    ours = our_modules()
    bundles = {}
    for label, rel in BUNDLES.items():
        path = os.path.join(core, rel)
        bundles[label] = read(path) if os.path.exists(path) else ""
    paths = names = 0
    cache = {}
    pattern = os.path.join(REPO, "spreadsheet_*/static/**/*.js")
    for path in sorted(glob.glob(pattern, recursive=True)):
        rel = os.path.relpath(path, REPO).replace(os.sep, "/")
        src = read(path)
        paths += check_js_paths(core, rel, src, ours, problems)
        names += check_js_names(core, rel, src, ours, bundles, cache, problems)
    return paths, names


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--core", default=os.environ.get("ODOO20_SRC", "E:/o20/src"))
    parser.add_argument("files", nargs="*", help="ignored; pre-commit passes names")
    args = parser.parse_args(argv)

    if not os.path.exists(os.path.join(args.core, VALIDATOR)):
        print(
            f"skipped: {args.core} is not an Odoo 20 checkout (set ODOO20_SRC to "
            f"one). This check needs the core source, not a database."
        )
        return 0

    problems = []
    checked = check_dashboard_fields(args.core, problems)
    paths, names = check_js(args.core, problems)
    print(f"against {args.core}:")
    print(f"  dashboard model/field pairs {checked}")
    print(f"  JS import paths {paths}, imported names {names}")
    print(f"  problems {len(problems)}")
    for problem in problems:
        print(f"PROBLEM {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
