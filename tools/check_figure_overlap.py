#!/usr/bin/env python3
"""Which cells of a shipped dashboard are hidden behind a figure?

A chart or scorecard is placed at a pixel offset over the grid, so nothing stops
it from being drawn on top of cells that hold formulas. The user then sees a
chart and, under it, whatever few rows stick out - the rest of the table is
there, computed, and invisible. No test can see this: the data is correct.

Row heights come from the sheet's `rows` config where it has one, and from
o-spreadsheet's default (23 px) where it does not; the same for columns (96 px).

    python tools/check_figure_overlap.py

Exit code: 0 when no cell is covered, 1 otherwise. Eleven of the thirteen
dashboards hid 30 to 70 cells each until 2026-12-08.
"""

import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
DEFAULT_ROW_H = 23
DEFAULT_COL_W = 96


def row_edges(sheet):
    sizes = {}
    for key, cfg in (sheet.get("rows") or {}).items():
        if isinstance(cfg, dict) and cfg.get("size"):
            sizes[int(key)] = cfg["size"]
    edges, y = {}, 0
    for index in range(sheet.get("rowNumber", 100)):
        height = sizes.get(index, DEFAULT_ROW_H)
        edges[index] = (y, y + height)
        y += height
    return edges


def col_edges(sheet):
    sizes = {}
    for key, cfg in (sheet.get("cols") or {}).items():
        if isinstance(cfg, dict) and cfg.get("size"):
            sizes[int(key)] = cfg["size"]
    edges, x = {}, 0
    for index in range(sheet.get("colNumber", 26)):
        width = sizes.get(index, DEFAULT_COL_W)
        edges[index] = (x, x + width)
        x += width
    return edges


def ref_to_index(ref):
    letters = "".join(c for c in ref if c.isalpha())
    digits = "".join(c for c in ref if c.isdigit())
    col = 0
    for ch in letters:
        col = col * 26 + (ord(ch) - 64)
    return col - 1, int(digits) - 1


rows_out = []
for path in sorted(glob.glob(os.path.join(REPO, "spreadsheet_*/data/files/*.json"))):
    rel = os.path.relpath(path, REPO).replace(os.sep, "/")
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    for sheet in data.get("sheets", []):
        figures = sheet.get("figures") or []
        if not figures:
            continue
        redges, cedges = row_edges(sheet), col_edges(sheet)
        boxes = []
        for fig in figures:
            off = fig.get("offset") or {}
            x0 = off.get("x", fig.get("x", 0))
            y0 = off.get("y", fig.get("y", 0))
            boxes.append(
                (
                    fig.get("tag"),
                    x0,
                    y0,
                    x0 + fig.get("width", 0),
                    y0 + fig.get("height", 0),
                )
            )
        hidden = []
        for ref, cell in (sheet.get("cells") or {}).items():
            content = cell if isinstance(cell, str) else (cell or {}).get("content", "")
            if not content:
                continue
            col, row = ref_to_index(ref)
            if row not in redges or col not in cedges:
                continue
            cx0, cx1 = cedges[col]
            cy0, cy1 = redges[row]
            for tag, fx0, fy0, fx1, fy1 in boxes:
                # fully covered, not merely touched at an edge
                if fx0 <= cx0 and fx1 >= cx1 and fy0 <= cy0 and fy1 >= cy1:
                    hidden.append((ref, content[:46], tag))
                    break
        if hidden:
            rows_out.append((rel, sheet.get("name"), len(hidden), sorted(hidden)))

print(f"{'workbook':<62} {'sheet':<16} cells hidden behind a figure")
for rel, name, count, hidden in rows_out:
    print(f"{os.path.basename(rel):<62} {name:<16} {count}")
    refs = sorted({h[0] for h in hidden})
    print("     " + ", ".join(refs[:14]) + (" ..." if len(refs) > 14 else ""))
    print("     e.g. " + "; ".join(f"{r}: {c}" for r, c, _t in hidden[:2]))
print()
print(f"workbooks with hidden cells: {len(rows_out)}")

sys.exit(1 if rows_out else 0)
