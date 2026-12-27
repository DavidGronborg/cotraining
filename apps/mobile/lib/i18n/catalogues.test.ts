// AC-8.6: the da and en catalogues are complete. Every key is in both languages with a non-empty
// value and the same interpolation placeholders; every key is used by the code; and no copy is
// rendered from a string literal outside the catalogue in a screen or component.
// The test names no key: it reads the catalogues and the source tree, so a slice that adds a key or a
// screen is checked as it stands. Source is parsed with the TypeScript compiler API, not a regex, so
// a key mentioned in a comment does not count as used, and a key held in a variable, built from a
// template (`camera.state.${state}`) or passed through a `t` parameter does.
import { readdirSync, readFileSync, statSync } from 'fs';
import { join, relative, sep } from 'path';
import * as ts from 'typescript';

import { da } from './da';
import { en } from './en';
import i18n from './index';

type Tree = { [key: string]: unknown };

function leaves(tree: Tree, prefix = ''): Map<string, unknown> {
  const out = new Map<string, unknown>();
  for (const [k, v] of Object.entries(tree)) {
    const key = prefix ? `${prefix}.${k}` : k;
    if (v !== null && typeof v === 'object') {
      for (const [ck, cv] of leaves(v as Tree, key)) out.set(ck, cv);
    } else {
      out.set(key, v);
    }
  }
  return out;
}

/** i18next placeholders: `{{name}}`, `{{- name}}` (unescaped) and `{{name, format}}`, as the name. */
const PLACEHOLDER = /\{\{\s*-?\s*([\w.]+)\s*(?:,[^}]*)?\}\}/g;

function placeholders(value: unknown): string[] {
  if (typeof value !== 'string') return [];
  return [...new Set([...value.matchAll(PLACEHOLDER)].map((m) => m[1]))].sort();
}

/** i18next plural suffixes: `t('pact.weeks', { count })` reads `pact.weeks_one` and `pact.weeks_other`. */
const PLURAL_SUFFIX = /_(zero|one|two|few|many|other)$/;

const APP_ROOT = join(__dirname, '..', '..');
/** The source directories scanned for key use; `app`, `components` and `features` also for literals. */
const SOURCE_DIRS = ['app', 'components', 'features', 'lib'];
const RENDER_DIRS = new Set(['app', 'components', 'features']);
const SKIP_DIRS = new Set(['node_modules', 'dist', '.expo']);
const CATALOGUES = new Set([join('lib', 'i18n', 'da.ts'), join('lib', 'i18n', 'en.ts')]);
const SOURCE = /\.tsx?$/;
const TEST = /\.test\.tsx?$/;

function walk(dir: string, out: string[] = []): string[] {
  for (const name of readdirSync(dir)) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) {
      if (!SKIP_DIRS.has(name)) walk(path, out);
    } else if (SOURCE.test(name) && !TEST.test(name) && !CATALOGUES.has(relative(APP_ROOT, path))) {
      out.push(path);
    }
  }
  return out;
}

type Source = { file: string; ast: ts.SourceFile; renders: boolean };

const SOURCES: Source[] = SOURCE_DIRS.flatMap((d) =>
  walk(join(APP_ROOT, d)).map((path) => {
    const file = relative(APP_ROOT, path).split(sep).join('/');
    const kind = path.endsWith('.tsx') ? ts.ScriptKind.TSX : ts.ScriptKind.TS;
    const ast = ts.createSourceFile(file, readFileSync(path, 'utf8'), ts.ScriptTarget.Latest, true, kind);
    return { file, ast, renders: RENDER_DIRS.has(d) && path.endsWith('.tsx') };
  }),
);

function visit(node: ts.Node, fn: (n: ts.Node) => void): void {
  fn(node);
  node.forEachChild((child) => visit(child, fn));
}

/** Every string literal and every template head in the scanned source: the key candidates. */
function keyCandidates(): { literals: Set<string>; heads: Set<string> } {
  const literals = new Set<string>();
  const heads = new Set<string>();
  for (const { ast } of SOURCES) {
    visit(ast, (n) => {
      if (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n)) literals.add(n.text);
      else if (ts.isTemplateExpression(n) && n.head.text.length > 0) heads.add(n.head.text);
    });
  }
  return { literals, heads };
}

/** JSX attributes whose value is shown or read aloud to the user. */
const COPY_ATTRIBUTES = new Set(['accessibilityLabel', 'accessibilityHint', 'placeholder', 'title', 'label', 'alt']);
const LETTER = /\p{L}/u;

type Literal = { file: string; line: number; text: string };

function isStringNode(n: ts.Node | undefined): n is ts.StringLiteral | ts.NoSubstitutionTemplateLiteral {
  return n !== undefined && (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n));
}

/** Copy rendered from a literal: JSX text, a copy attribute, a `{'...'}` child, an Alert.alert argument. */
function renderedLiterals(): Literal[] {
  const found: Literal[] = [];
  for (const { file, ast, renders } of SOURCES) {
    if (!renders) continue;
    const add = (n: ts.Node, text: string) => {
      if (!LETTER.test(text)) return;
      const line = ast.getLineAndCharacterOfPosition(n.getStart(ast)).line + 1;
      found.push({ file, line, text: text.trim() });
    };
    visit(ast, (n) => {
      if (ts.isJsxText(n)) {
        add(n, n.text);
      } else if (ts.isJsxAttribute(n) && COPY_ATTRIBUTES.has(n.name.getText(ast))) {
        const init = n.initializer;
        if (isStringNode(init)) add(init, init.text);
        else if (init && ts.isJsxExpression(init) && isStringNode(init.expression)) {
          add(init.expression, init.expression.text);
        }
      } else if (ts.isJsxExpression(n) && (ts.isJsxElement(n.parent) || ts.isJsxFragment(n.parent))) {
        if (isStringNode(n.expression)) add(n.expression, n.expression.text);
      } else if (
        ts.isCallExpression(n) &&
        ts.isPropertyAccessExpression(n.expression) &&
        n.expression.getText(ast) === 'Alert.alert'
      ) {
        for (const arg of n.arguments) if (isStringNode(arg)) add(arg, arg.text);
      }
    });
  }
  return found;
}

/**
 * Literals the literal test accepts, each with the reason it is not catalogue copy. Matched on the
 * file (relative to apps/mobile, forward slashes) and the trimmed text. Keep it short.
 */
const ALLOWED: { file: string; text: string; reason: string }[] = [];

describe('catalogues (AC-8.6)', () => {
  const daKeys = leaves(da);
  const enKeys = leaves(en);

  it('has the same keys in da and en', () => {
    const missingInEn = [...daKeys.keys()].filter((k) => !enKeys.has(k));
    const missingInDa = [...enKeys.keys()].filter((k) => !daKeys.has(k));
    expect({ missingInEn, missingInDa }).toEqual({ missingInEn: [], missingInDa: [] });
  });

  it('has a non-empty string at every leaf', () => {
    const empty = [...daKeys, ...enKeys]
      .filter(([, v]) => typeof v !== 'string' || v.trim().length === 0)
      .map(([k]) => k);
    expect(empty).toEqual([]);
  });

  it('has the same placeholders in da and en', () => {
    const differ = [...daKeys.keys()]
      .filter((k) => enKeys.has(k))
      .map((k) => ({ key: k, da: placeholders(daKeys.get(k)), en: placeholders(enKeys.get(k)) }))
      .filter((p) => p.da.join(',') !== p.en.join(','));
    expect(differ).toEqual([]);
  });

  it('scans the app source', () => {
    // A walker that finds nothing would pass the two tests below vacuously.
    expect(SOURCES.filter((s) => s.renders).length).toBeGreaterThan(0);
  });

  it('has no key the code does not use', () => {
    const { literals, heads } = keyCandidates();
    const used = (key: string) =>
      literals.has(key) ||
      literals.has(key.replace(PLURAL_SUFFIX, '')) ||
      [...heads].some((h) => key.startsWith(h) && key !== h);
    expect([...daKeys.keys()].filter((k) => !used(k))).toEqual([]);
  });

  it('renders no string literal outside the catalogue in screens and components', () => {
    for (const a of ALLOWED) expect(a.reason.trim().length).toBeGreaterThan(0);
    const unexplained = renderedLiterals()
      .filter((l) => !ALLOWED.some((a) => a.file === l.file && a.text === l.text))
      .map((l) => `${l.file}:${l.line} ${l.text}`);
    expect(unexplained).toEqual([]);
  });

  it('starts in Danish', () => {
    expect(i18n.language).toBe('da');
  });
});
