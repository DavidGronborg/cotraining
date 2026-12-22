#!/usr/bin/env node
// Checks the static export in out/ after `next build` and write-association.mjs:
//
//   - the Danish landing (index.html, lang="da"), the English landing (en/index.html, lang="en") and the
//     invite placeholder (i/<PLACEHOLDER_INVITE_CODE>/index.html) exist;
//   - both association files exist, parse as JSON and have the expected shape;
//   - staticwebapp.config.json rewrites /i/* to the pre-rendered placeholder;
//   - no third-party request: no .html, .js or .css file loads a script, stylesheet or other resource from
//     another host (a <script src>, <link href>, <img>/<iframe> src, CSS @import or url(), or fetch() of an
//     absolute or protocol-relative URL). Plain strings are not scanned, so the www.w3.org namespace, React's
//     react.dev error-decoder links and Next's nextjs.org doc links in the bundled runtime pass; as a
//     script or link source they fail like any other host.
//
// Zero dependencies. `verifyExport(outDir)` returns a list of problems; run directly, it checks this
// package's out/ and exits 1 on any problem.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = dirname(fileURLToPath(import.meta.url));

// The literal in lib/site.ts, read from source so the two cannot drift (this script has no TypeScript loader).
export function placeholderInviteCode(siteTs = join(HERE, '..', 'lib', 'site.ts')) {
  const m = readFileSync(siteTs, 'utf8').match(/PLACEHOLDER_INVITE_CODE\s*=\s*'([^']+)'/);
  if (!m) throw new Error(`PLACEHOLDER_INVITE_CODE not found in ${siteTs}`);
  return m[1];
}

const EXTERNAL = String.raw`(?:https?:)?\/\/`;
// Each pattern applies to the file types it can load from. The CSS patterns are lower-case and CSS-only: in a
// JS bundle `new URL("https://...")` is a feature test in a polyfill, not a request.
const SOURCE_PATTERNS = [
  ['script source', ['html', 'js'], new RegExp(String.raw`<script\b[^>]*\bsrc\s*=\s*["']?${EXTERNAL}`, 'i')],
  ['link source', ['html', 'js'], new RegExp(String.raw`<link\b[^>]*\bhref\s*=\s*["']?${EXTERNAL}`, 'i')],
  ['embedded source', ['html'], new RegExp(String.raw`<(?:img|iframe|source|video|audio)\b[^>]*\bsrc\s*=\s*["']?${EXTERNAL}`, 'i')],
  ['CSS import', ['css', 'html'], new RegExp(String.raw`@import\s+(?:url\(\s*)?["']?${EXTERNAL}`)],
  ['CSS url()', ['css'], new RegExp(String.raw`\burl\(\s*["']?${EXTERNAL}`)],
  ['fetch', ['html', 'js'], new RegExp(String.raw`\bfetch\(\s*["'\x60]${EXTERNAL}`)],
];

function readJson(path, problems, label) {
  if (!existsSync(path)) {
    problems.push(`missing ${label}`);
    return undefined;
  }
  try {
    return JSON.parse(readFileSync(path, 'utf8'));
  } catch {
    problems.push(`${label} is not valid JSON`);
    return undefined;
  }
}

function walk(dir) {
  const out = [];
  for (const name of readdirSync(dir)) {
    const p = join(dir, name);
    if (statSync(p).isDirectory()) out.push(...walk(p));
    else out.push(p);
  }
  return out;
}

export function verifyExport(outDir, { inviteCode = placeholderInviteCode() } = {}) {
  const problems = [];
  if (!existsSync(outDir)) return [`missing ${outDir}: run next build first`];

  const invitePage = `i/${inviteCode}/index.html`;
  for (const [page, lang] of [
    ['index.html', 'da'],
    ['en/index.html', 'en'],
    [invitePage, 'da'],
  ]) {
    const path = join(outDir, ...page.split('/'));
    if (!existsSync(path)) {
      problems.push(`missing ${page}`);
      continue;
    }
    if (!new RegExp(`<html[^>]*\\blang="${lang}"`).test(readFileSync(path, 'utf8'))) {
      problems.push(`${page} lacks <html lang="${lang}">`);
    }
  }

  const appleShape = (label, data) => {
    const d = data?.applinks?.details;
    if (data !== undefined && !(Array.isArray(d) && d.length > 0 && Array.isArray(d[0].appIDs))) {
      problems.push(`${label} lacks applinks.details[0].appIDs`);
    }
  };
  appleShape('.well-known/apple-app-site-association', readJson(join(outDir, '.well-known', 'apple-app-site-association'), problems, '.well-known/apple-app-site-association'));
  appleShape('apple-app-site-association', readJson(join(outDir, 'apple-app-site-association'), problems, 'apple-app-site-association'));
  const links = readJson(join(outDir, '.well-known', 'assetlinks.json'), problems, '.well-known/assetlinks.json');
  if (
    links !== undefined &&
    !(Array.isArray(links) && links[0]?.target?.namespace === 'android_app' && Array.isArray(links[0]?.target?.sha256_cert_fingerprints))
  ) {
    problems.push('.well-known/assetlinks.json lacks an android_app target with sha256_cert_fingerprints');
  }

  const swa = readJson(join(outDir, 'staticwebapp.config.json'), problems, 'staticwebapp.config.json');
  if (swa !== undefined) {
    const rule = Array.isArray(swa.routes) ? swa.routes.find((r) => r.route === '/i/*') : undefined;
    if (rule?.rewrite !== `/${invitePage}`) {
      problems.push(`staticwebapp.config.json must rewrite /i/* to /${invitePage}`);
    }
  }

  for (const file of walk(outDir)) {
    const ext = file.match(/\.(html|js|css)$/)?.[1];
    if (ext === undefined) continue;
    const text = readFileSync(file, 'utf8');
    for (const [kind, types, re] of SOURCE_PATTERNS) {
      if (!types.includes(ext)) continue;
      const m = text.match(re);
      if (m) problems.push(`${relative(outDir, file).split('\\').join('/')}: external ${kind}: ${m[0].slice(0, 120)}`);
    }
  }
  return problems;
}

const isMain = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const problems = verifyExport(join(HERE, '..', 'out'));
  for (const p of problems) console.error(`verify-export: ${p}`);
  if (problems.length > 0) process.exit(1);
  console.log('verify-export: ok');
}
