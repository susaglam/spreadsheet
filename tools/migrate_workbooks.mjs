/**
 * Persist the migration o-spreadsheet already runs on every open.
 *
 * Eleven shipped workbooks declare the integer data revision 12, which
 * o-spreadsheet reads as "Odoo 15.4": 37 of its 48 registered migration steps
 * then run every time a user opens the dashboard, and the day Odoo prunes the
 * old steps they stop loading at all. The migration itself is JavaScript and
 * only ever runs in the browser, so the stored file never changes.
 *
 * This runs the SAME code - Odoo's own o_spreadsheet.js bundle plus the twelve
 * Odoo-side steps of migration.js - over each file in Node, and writes back
 * what load() returns. No database, no browser, and the result is exactly what
 * the client would have produced.
 *
 *   node migrate_workbooks.mjs --core E:/o20/src --repo E:/odoo-modules/spreadsheet [--write]
 */
import { readFileSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import path from "node:path";
import process from "node:process";

const args = process.argv.slice(2);
const opt = (name, fallback) => {
    const i = args.indexOf(`--${name}`);
    return i === -1 ? fallback : args[i + 1];
};
const CORE = opt("core", "E:/o20/src");
const REPO = opt("repo", "E:/odoo-modules/spreadsheet");
const WRITE = args.includes("--write");

const BUNDLE = path.join(CORE, "addons/spreadsheet/static/src/o_spreadsheet/o_spreadsheet.js");
const ODOO_STEPS = path.join(CORE, "addons/spreadsheet/static/src/o_spreadsheet/migration.js");

// --- the two globals the bundle expects -------------------------------------
// It is an odoo.define() module whose only dependency is @odoo/owl, and it
// touches owl at evaluation time (class bodies, xml`...` templates). None of
// that is reached by load(), so a permissive stub is enough; anything the
// migration really needs comes from the bundle itself.
// The real owl, not a stub: the bundle spreads owl's `types` into its own
// (`{...types, function: ...}`), and a Proxy has no enumerable own keys to
// spread, so every validator came out undefined. owl.js is an IIFE assigning a
// global, so it only has to be evaluated and captured.
function loadOwl(core) {
    const source = readFileSync(path.join(core, "addons/web/static/lib/owl/owl.js"), "utf8");
    // eslint-disable-next-line no-new-func
    return new Function(`${source}\nreturn owl;`)();
}

function deepStub(label) {
    const base = function stub() {};
    Object.defineProperty(base, "name", { value: label, configurable: true });
    const cache = new Map();
    return new Proxy(base, {
        get(target, prop) {
            // Keep the real function plumbing: `class X extends stub.y("").constructor`
            // and `instanceof` both need prototype / constructor to be genuine.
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
        has() {
            return true;
        },
        apply() {
            return deepStub(`${label}()`);
        },
        construct() {
            return {};
        },
    });
}

const owl = loadOwl(CORE);
// Anything owl genuinely lacks in Node falls back to a stub rather than
// crashing the evaluation of a class body the migration never reaches.
const owlStub = new Proxy(owl, {
    get(target, prop) {
        if (prop in target) {
            return target[prop];
        }
        return deepStub(`owl.${String(prop)}`);
    },
    has() {
        return true;
    },
});

let bundleExports = null;
globalThis.odoo = {
    define(name, deps, factory) {
        bundleExports = factory((dep) => {
            if (dep === "@odoo/owl") {
                return owlStub;
            }
            throw new Error(`the bundle asked for an unexpected dependency: ${dep}`);
        });
    },
};

const require_ = createRequire(import.meta.url);
void require_;

// --- load the bundle --------------------------------------------------------
const bundleSource = readFileSync(BUNDLE, "utf8");
// eslint-disable-next-line no-new-func
new Function(bundleSource)();
if (!bundleExports || typeof bundleExports.load !== "function") {
    throw new Error("the bundle evaluated but exported no load()");
}
const spreadsheet = bundleExports;
console.log(`o-spreadsheet ${spreadsheet.__info__?.version} (${spreadsheet.__info__?.hash})`);

// --- register Odoo's own steps ---------------------------------------------
// migration.js is an ESM file whose only import is the bundle, so the import
// line is replaced by a parameter and the rest runs untouched.
let stepsSource = readFileSync(ODOO_STEPS, "utf8");
stepsSource = stepsSource.replace(
    /^import \* as spreadsheet from ["']@odoo\/o-spreadsheet["'];?$/m,
    ""
);
if (/^\s*import /m.test(stepsSource)) {
    throw new Error("migration.js has an import this script does not handle");
}
// eslint-disable-next-line no-new-func
new Function("spreadsheet", stepsSource)(spreadsheet);

const steps = spreadsheet.registries.migrationStepRegistry.getKeys();
console.log(`migration steps registered: ${steps.length}`);

// --- migrate every shipped workbook ----------------------------------------
const WORKBOOKS = JSON.parse(readFileSync(opt("list", ""), "utf8"));
let changed = 0;
for (const rel of WORKBOOKS) {
    const file = path.join(REPO, rel);
    const before = JSON.parse(readFileSync(file, "utf8"));
    const declared = before.version;
    // load() mutates its argument, so it gets a copy.
    const after = spreadsheet.load(JSON.parse(JSON.stringify(before)), false);
    // `odooVersion` is read in three places and written in none: nothing in Odoo
    // 20 ever sets it, so a workbook a modern client exports simply has no such
    // key (OCA's own 19.3.10 workbook included). Leaving the old value behind
    // would be worse than wrong - the migration has just moved the data to the
    // >= 19.3 shapes, and validate_data.py branches on odooVersion: with 4 still
    // there it looks for `odoo_*` chart types and for the filter's pivotFields /
    // listFields, neither of which exists any more, so the dashboard constraint
    // would silently stop seeing the charts and the filter fields.
    delete after.odooVersion;
    const same = JSON.stringify(after) === JSON.stringify(before);
    console.log(
        `${rel}\n    version ${JSON.stringify(declared)} -> ${JSON.stringify(after.version)}` +
            `  odooVersion ${JSON.stringify(before.odooVersion)} -> ${JSON.stringify(after.odooVersion)}` +
            `  ${same ? "unchanged" : "migrated"}`
    );
    if (!same && WRITE) {
        writeFileSync(file, `${JSON.stringify(after, null, 2)}\n`, "utf8");
        changed += 1;
    }
}
console.log(`\n${WRITE ? `written: ${changed}` : "dry run, nothing written"}`);
