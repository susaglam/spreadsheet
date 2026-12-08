/**
 * Every function a shipped workbook calls must be registered in Odoo 20.
 *
 * The test suite proves the DATA of a dashboard (it runs each data source's
 * read_group), but not its FORMULAS: those are evaluated in the browser, so a
 * function name the engine does not know shows the user `#NAME?` in the cell
 * and nothing fails anywhere. That is exactly the kind of thing a migration can
 * introduce - the one persisted here rewrote `ODOO.LIST(..)` into
 * `ODOO.LIST.VALUE(..)` in about fifty cells per workbook.
 *
 * The allow-list is taken from the live registries, not from a list typed here:
 * o-spreadsheet's own functionRegistry (the bundle, loaded the same way as in
 * migrate_workbooks.mjs) plus every `functionRegistry.add("X", ...)` in Odoo's
 * spreadsheet addons, and this repository's own (ODOO.FORECAST, ODOO.YOY ...).
 *
 * Run it when the Odoo core pin moves - next to tools/port20/core_bump_report.py
 * in the cs-odoo-modules repo - and after anything rewrites a workbook's
 * formulas, such as tools/migrate_workbooks.mjs. It is deliberately NOT a
 * pre-commit hook: a local `language: node` hook needs a package.json or
 * additional_dependencies this repository has no other use for, and WSL - where
 * the gate has to run - has no node of its own. The frequency this earns is once
 * per core bump, not once per commit.
 *
 *   node tools/check_functions.mjs                        # whole repository
 *   node tools/check_functions.mjs --core <odoo20 checkout> --list <file.json>
 */
import { readFileSync, readdirSync, statSync } from "node:fs";
import path from "node:path";
import process from "node:process";

const args = process.argv.slice(2);
const opt = (name, fallback) => {
    const i = args.indexOf(`--${name}`);
    return i === -1 ? fallback : args[i + 1];
};
const CORE = opt("core", "E:/o20/src");
const REPO = opt("repo", "E:/odoo-modules/spreadsheet");

function loadOwl(core) {
    const source = readFileSync(path.join(core, "addons/web/static/lib/owl/owl.js"), "utf8");
    return new Function(`${source}\nreturn owl;`)();
}

function deepStub(label) {
    const base = function stub() {};
    const cache = new Map();
    return new Proxy(base, {
        get(target, prop) {
            if (prop === "prototype" || prop === "constructor" || prop === "name") {
                return target[prop];
            }
            if (typeof prop === "symbol") {
                return target[prop];
            }
            if (!cache.has(prop)) {
                cache.set(prop, deepStub(`${label}.${String(prop)}`));
            }
            return cache.get(prop);
        },
        set(target, prop, value) {
            cache.set(prop, value);
            return true;
        },
        has: () => true,
        apply: () => deepStub(`${label}()`),
        construct: () => ({}),
    });
}

const owl = loadOwl(CORE);
const owlStub = new Proxy(owl, {
    get: (t, p) => (p in t ? t[p] : deepStub(`owl.${String(p)}`)),
    has: () => true,
});
let bundle = null;
globalThis.odoo = {
    define(name, deps, factory) {
        bundle = factory((dep) => {
            if (dep === "@odoo/owl") {
                return owlStub;
            }
            throw new Error(`unexpected dependency ${dep}`);
        });
    },
};
new Function(readFileSync(path.join(CORE, "addons/spreadsheet/static/src/o_spreadsheet/o_spreadsheet.js"), "utf8"))();

const known = new Set(bundle.registries.functionRegistry.getKeys());
const coreCount = known.size;

// Odoo's own functions are registered by its addon JS, which is not loaded here.
function walk(dir, out = []) {
    for (const entry of readdirSync(dir)) {
        const full = path.join(dir, entry);
        if (statSync(full).isDirectory()) {
            walk(full, out);
        } else if (entry.endsWith(".js")) {
            out.push(full);
        }
    }
    return out;
}
function scanRegistrations(root) {
    // `functionRegistry.add("NAME", ...)` in every addon's static/src.
    let added = 0;
    let dirs;
    try {
        dirs = readdirSync(root);
    } catch {
        return 0;
    }
    for (const addon of dirs) {
        const staticSrc = path.join(root, addon, "static/src");
        let files;
        try {
            files = statSync(staticSrc).isDirectory() ? walk(staticSrc) : [];
        } catch {
            continue;
        }
        for (const file of files) {
            const text = readFileSync(file, "utf8");
            for (const m of text.matchAll(/functionRegistry\s*\.\s*add\(\s*["']([^"']+)["']/g)) {
                if (!known.has(m[1])) {
                    added += 1;
                }
                known.add(m[1]);
            }
        }
    }
    return added;
}

const byOdoo = scanRegistrations(path.join(CORE, "addons")) + scanRegistrations(path.join(CORE, "odoo/addons"));
// Our own custom functions (spreadsheet_forecast_oca, spreadsheet_period_comparison_oca).
const byUs = scanRegistrations(REPO);
console.log(
    `functions registered: ${coreCount} by o-spreadsheet + ${byOdoo} by Odoo's addons` +
        ` + ${byUs} by this repository`
);

// --- what the workbooks call ------------------------------------------------
const CALL = /([A-Z][A-Z0-9_.]*)\s*\(/g;
const listFile = opt("list", "");
const workbooks = listFile
    ? JSON.parse(readFileSync(listFile, "utf8"))
    : readdirSync(REPO)
          .filter((d) => d.startsWith("spreadsheet_"))
          .flatMap((d) => {
              const dir = path.join(REPO, d, "data/files");
              try {
                  return readdirSync(dir)
                      .filter((f) => f.endsWith(".json"))
                      .map((f) => `${d}/data/files/${f}`);
              } catch {
                  return [];
              }
          })
          .sort();
const missing = new Map();
let calls = 0;
for (const rel of workbooks) {
    const data = JSON.parse(readFileSync(path.join(REPO, rel), "utf8"));
    for (const sheet of data.sheets || []) {
        for (const [ref, cell] of Object.entries(sheet.cells || {})) {
            const content = typeof cell === "string" ? cell : (cell || {}).content || "";
            if (!content.startsWith("=")) {
                continue;
            }
            for (const m of content.matchAll(CALL)) {
                const name = m[1];
                calls += 1;
                if (!known.has(name)) {
                    const key = `${name}`;
                    if (!missing.has(key)) {
                        missing.set(key, []);
                    }
                    missing.get(key).push(`${rel} ${sheet.name}!${ref}: ${content}`);
                }
            }
        }
    }
}
console.log(`function calls in the workbooks: ${calls}`);
console.log(`names not registered anywhere: ${missing.size}`);
for (const [name, where] of missing) {
    console.log(`PROBLEM ${name} is not a registered function - ${where.length} cell(s)`);
    console.log(`    e.g. ${where[0]}`);
}
process.exit(missing.size ? 1 : 0);
