// AC-8.6 for the web copy: lib/copy.ts holds the same keys in da and en, a non-empty string at every leaf, the
// three landing points in both, and the same placeholders in both. The test names no key. copy.ts is TypeScript and
// the Node floor (22.13) does not strip types by default, so the file is transpiled with the installed TypeScript
// and evaluated in a fresh context. It has no imports, which the transpile step would otherwise have to resolve.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { test } from 'node:test';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

const HERE = dirname(fileURLToPath(import.meta.url));
const require = createRequire(import.meta.url);
const ts = require('typescript');

function loadCopy() {
  const source = readFileSync(join(HERE, 'copy.ts'), 'utf8');
  const { outputText } = ts.transpileModule(source, {
    compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2022 },
  });
  const mod = { exports: {} };
  vm.runInNewContext(outputText, { module: mod, exports: mod.exports });
  return mod.exports;
}

/** Leaf path to value; arrays flatten by index, so `points.0` is a leaf. */
function leaves(tree, prefix = '') {
  const out = new Map();
  for (const [k, v] of Object.entries(tree)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v !== null && typeof v === 'object') for (const [ck, cv] of leaves(v, key)) out.set(ck, cv);
    else out.set(key, v);
  }
  return out;
}

/** `{{name}}` (i18next style, as in the app) and `{name}`, as the name. */
const PLACEHOLDER = /\{\{\s*-?\s*([\w.]+)\s*(?:,[^}]*)?\}\}|\{(\w+)\}/g;

function placeholders(value) {
  if (typeof value !== 'string') return [];
  return [...new Set([...value.matchAll(PLACEHOLDER)].map((m) => m[1] ?? m[2]))].sort();
}

const { COPY, DEFAULT_LOCALE } = loadCopy();

test('copy has exactly the locales da and en, Danish first', () => {
  assert.deepEqual(Object.keys(COPY).sort(), ['da', 'en']);
  assert.equal(DEFAULT_LOCALE, 'da');
});

test('da and en have the same keys', () => {
  const da = leaves(COPY.da);
  const en = leaves(COPY.en);
  assert.ok(da.size > 0, 'the da copy has no leaf');
  assert.deepEqual(
    { missingInEn: [...da.keys()].filter((k) => !en.has(k)), missingInDa: [...en.keys()].filter((k) => !da.has(k)) },
    { missingInEn: [], missingInDa: [] },
  );
});

test('every leaf is a non-empty string', () => {
  const empty = [];
  for (const locale of ['da', 'en']) {
    for (const [k, v] of leaves(COPY[locale])) {
      if (typeof v !== 'string' || v.trim().length === 0) empty.push(`${locale}.${k}`);
    }
  }
  assert.deepEqual(empty, []);
});

test('the landing has three points in each language', () => {
  assert.equal(COPY.da.points.length, 3);
  assert.equal(COPY.en.points.length, 3);
});

test('da and en have the same placeholders', () => {
  const da = leaves(COPY.da);
  const en = leaves(COPY.en);
  const differ = [...da.keys()]
    .filter((k) => en.has(k))
    .map((k) => ({ key: k, da: placeholders(da.get(k)), en: placeholders(en.get(k)) }))
    .filter((p) => p.da.join(',') !== p.en.join(','));
  assert.deepEqual(differ, []);
});
