#!/usr/bin/env python3
"""Check every dashboard workbook this repository ships, without a database.

Two things no test can tell you until a database exists, and that a reviewer
cannot see by reading JSON:

* **readable** - the walkers of the shared dashboard contract
  (``spreadsheet_dashboard_oca/tests/common.py``) must be able to take the
  workbook apart. The repository ships two workbook generations, so a chart is
  an Odoo chart either through ``dataSource`` (19.3 onwards, also inside a
  ``carousel``) or through a legacy ``odoo_*`` type, and a list column is either
  ``{"name": ...}`` or a bare string. A walker that silently finds nothing
  checks nothing, which is how seven menu links went unchecked once.
* **current** - the ``version`` a workbook declares decides where o-spreadsheet
  enters its migration chain on every single open. A workbook left at the
  integer ``12`` means "Odoo 15.4", which is 37 of the 48 registered steps, on
  every open, for every user; and the day Odoo prunes the old steps it stops
  loading. ``--max-steps`` is the budget.

The walkers are imported from the test file on purpose: one definition of what a
data source is, used by this hook and by the tests.

    python tools/check_workbooks.py                  # whole repository
    python tools/check_workbooks.py <file.json> ...  # only these (pre-commit)
    python tools/check_workbooks.py --max-steps 40   # loosen the revision budget

Exit code: 0 when every workbook is readable and inside the budget, 1 otherwise.
"""

import argparse
import functools
import glob
import importlib.util
import json
import os
import re
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
CONTRACT = os.path.join(REPO, "spreadsheet_dashboard_oca", "tests", "common.py")
WORKBOOKS = "spreadsheet_*/data/files/*.json"

# o-spreadsheet used an incrementing integer before it moved to release names:
# o_spreadsheet.js, LEGACY_VERSION_MAPPING.
LEGACY_VERSION = {
    25: "18.2",
    24: "18.1.1",
    23: "18.1",
    22: "18.0.4",
    21: "18.0.3",
    20: "18.0.2",
    19: "18.0.1",
    18: "18.0",
    17: "17.4",
    16: "17.3",
    15: "17.2",
    14.5: "16.4.1",
    14: "16.4",
    13: "16.3",
    12.5: "15.4.1",
    12: "15.4",
    11: "0.10",
    10: "0.9",
    9: "0.8",
    8: "0.7",
    7: "0.6",
    6: "0.5",
    5: "0.4",
    4: "0.3",
    3: "0.2",
    2: "0.1",
    1: "0",
}


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def load_walkers():
    """Import the contract's walkers with the three odoo names it needs stubbed."""
    stub_tests = types.ModuleType("odoo.tests")
    stub_tests.TransactionCase = type("TransactionCase", (), {})
    stub_safe_eval = types.ModuleType("odoo.tools.safe_eval")
    stub_safe_eval.safe_eval = lambda expr, ctx=None: []
    stub_safe_eval.datetime = types.SimpleNamespace()
    stub_validation = types.ModuleType("odoo.tools.view_validation")
    stub_validation.get_domain_value_names = lambda domain: (set(), set())
    stubs = {
        "odoo": types.ModuleType("odoo"),
        "odoo.tests": stub_tests,
        "odoo.tools": types.ModuleType("odoo.tools"),
        "odoo.tools.safe_eval": stub_safe_eval,
        "odoo.tools.view_validation": stub_validation,
    }
    saved = {name: sys.modules.get(name) for name in stubs}
    try:
        sys.modules.update(stubs)
        spec = importlib.util.spec_from_file_location("_dashboard_contract", CONTRACT)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        return module.DashboardDataCase()
    finally:
        for name, previous in saved.items():
            if previous is None:
                sys.modules.pop(name, None)
            else:
                sys.modules[name] = previous


def compare_versions(left, right):
    """o-spreadsheet's own comparison: part by part, a missing part is 0."""
    one = [int(p) for p in str(left).split(".")]
    two = [int(p) for p in str(right).split(".")]
    for index in range(max(len(one), len(two))):
        first = one[index] if index < len(one) else 0
        second = two[index] if index < len(two) else 0
        if first != second:
            return 1 if first > second else -1
    return 0


def migration_steps(core):
    """Every registered step version, sorted, or [] when the core is not here."""
    bundle = os.path.join(
        core, "addons/spreadsheet/static/src/o_spreadsheet/o_spreadsheet.js"
    )
    odoo_side = os.path.join(
        core, "addons/spreadsheet/static/src/o_spreadsheet/migration.js"
    )
    if not os.path.exists(bundle):
        return []
    src = read(bundle)
    start = src.find("migrationStepRegistry = new Registry()")
    end = src.find("const INITIAL_SHEET_ID")
    # The core registers its steps as one chained .add(...), so a grep for
    # `migrationStepRegistry.add(` finds 1 of the 36.
    region = src[start:end] if start >= 0 else ""
    steps = re.findall(r'\.add\("([0-9][0-9.]*)"', region)
    if os.path.exists(odoo_side):
        steps += re.findall(
            r'migrationStepRegistry\.add\("([0-9][0-9.]*)"', read(odoo_side)
        )
    return sorted(set(steps), key=functools.cmp_to_key(compare_versions))


def steps_on_open(declared, steps):
    """How many migration steps run every time this workbook is opened."""
    if not steps or declared is None:
        return None
    if isinstance(declared, (int, float)):
        version = LEGACY_VERSION.get(declared, declared)
    else:
        version = declared
    for index, step in enumerate(steps):
        if compare_versions(step, version) >= 0:
            return len(steps) - index - 1
    return None


def check_one(case, path, steps, max_steps, problems):
    """Walk one workbook; return its row for the table."""
    rel = os.path.relpath(path, REPO).replace(os.sep, "/")
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except (OSError, ValueError) as exc:
        problems.append(f"{rel}: unreadable JSON ({exc})")
        return None
    sources = list(case._data_sources(data))
    charts = case._odoo_charts(data)
    menus = list(case._menu_xmlids(data))
    for label, _model, definition in sources:
        try:
            measures, groupbys, _domain = case._source_parts(label, definition)
        except Exception as exc:  # noqa: BLE001 - report it, never abort the sweep
            problems.append(
                f"{rel}: {label} cannot be read ({type(exc).__name__}: {exc})"
            )
            continue
        for spec in list(measures) + list(groupbys):
            if not isinstance(spec, str) or not spec:
                problems.append(f"{rel}: {label} has an unreadable field spec {spec!r}")
    declared = data.get("version")
    needed = steps_on_open(declared, steps)
    if needed is not None and needed > max_steps:
        problems.append(
            f"{rel}: declares data revision {declared!r}, so {needed} of the "
            f"{len(steps)} migration steps run on every open (budget {max_steps}). "
            f"Open it in Odoo 20 and save it, or re-export it."
        )
    return (
        rel,
        len(sources),
        len(charts),
        len(menus),
        declared,
        "-" if needed is None else needed,
    )


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("files", nargs="*", help="workbooks to check; default: all")
    parser.add_argument(
        "--core",
        default=os.environ.get("ODOO20_SRC", "E:/o20/src"),
        help="Odoo 20 checkout, for the migration-step count",
    )
    parser.add_argument(
        "--max-steps",
        type=int,
        default=10,
        help="most migration steps a workbook may need on open",
    )
    args = parser.parse_args(argv)

    paths = args.files or sorted(glob.glob(os.path.join(REPO, WORKBOOKS)))
    paths = [p for p in paths if p.endswith(".json")]
    if not paths:
        print("no workbook to check")
        return 0

    case = load_walkers()
    steps = migration_steps(args.core)
    if not steps:
        print(
            f"note: {args.core} is not a readable Odoo 20 checkout, so the data "
            f"revision of each workbook is reported but not judged (set ODOO20_SRC)"
        )

    problems = []
    rows = [
        r
        for r in (check_one(case, p, steps, args.max_steps, problems) for p in paths)
        if r
    ]
    width = max((len(r[0]) for r in rows), default=10)
    header = ("workbook", "sources", "charts", "menus", "revision", "steps")
    print(
        f"{header[0]:<{width}} {header[1]:>7} {header[2]:>6} "
        f"{header[3]:>5} {header[4]:>9} {header[5]:>5}"
    )
    for rel, sources, charts, menus, declared, needed in rows:
        print(
            f"{rel:<{width}} {sources:>7} {charts:>6} "
            f"{menus:>5} {declared!s:>9} {needed!s:>5}"
        )
    print()
    print(
        f"workbooks {len(rows)} - data sources {sum(r[1] for r in rows)}, "
        f"Odoo charts {sum(r[2] for r in rows)}, "
        f"menu links {sum(r[3] for r in rows)} - problems {len(problems)}"
    )
    for problem in problems:
        print(f"PROBLEM {problem}")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
