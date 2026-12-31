#!/usr/bin/env node
// Checks the static export in out/ after `next build` and write-association.mjs:
//
//   - the Danish landing (index.html, lang="da"), the English landing (en/index.html, lang="en") and the two
//     invite shells (i/<PLACEHOLDER_INVITE_CODE>/index.html, lang="da"; en/i/<code>/index.html, lang="en") exist;
//   - both invite shells carry <meta name="referrer" content="no-referrer"> and no <form> or <iframe>;
//   - the two magic-link fallback pages (auth/magic-link/index.html, lang="da"; en/auth/magic-link/index.html,
//     lang="en"; W14d) exist with the same meta and no <form> or <iframe>, and their HTML never reads the query
//     string (location.search, URLSearchParams, searchParams). Only the page HTML is scanned: Next's shared
//     runtime chunks read location.search for their router, and verifySource below keeps the page's own source
//     a server component that reads nothing;
//   - both association files exist, parse as JSON and have the expected shape, and every Apple
//     applinks.details entry has the /i/* and /auth/magic-link components (INVITE_COMPONENT, AUTH_COMPONENT in
//     write-association.mjs);
//   - staticwebapp.config.json rewrites /i/* and /en/i/* to the pre-rendered shells, and serves /auth/* and
//     /en/auth/* with Referrer-Policy no-referrer and Cache-Control no-store;
//   - no third-party request: no .html, .js or .css file loads a script, stylesheet or other resource from
//     another host (a <script src>, <link href>, <img>/<iframe> src, CSS @import or url(), or fetch() of an
//     absolute or protocol-relative URL). Plain strings are not scanned, so the www.w3.org namespace, React's
//     react.dev error-decoder links and Next's nextjs.org doc links in the bundled runtime pass; as a
//     script or link source they fail like any other host. A fetch of the configured API origin
//     (COTRAINING_API_BASE_URL, or the `apiOrigin` option) is first party and passes; any other host fails.
//
// `verifySource(webRoot)` scans the package's own source (app/, components/, lib/) for cookies, browser storage,
// beacons, raw HTML, next/script and next/font/google. `previewFieldAccess(text)` lists every preview or terms
// field a source text reads that the public preview does not return.
//
// Zero dependencies. Each function returns a list of problems; run directly, the script checks this package's
// out/ and source and exits 1 on any problem.
import { existsSync, readFileSync, readdirSync, statSync } from 'node:fs';
import { dirname, join, relative, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

import { PREVIEW_FIELDS, TERMS_FIELDS } from '../lib/invite.mjs';
import { AUTH_COMPONENT, INVITE_COMPONENT } from './write-association.mjs';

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
];
// fetch() of an absolute or protocol-relative URL, global and with the host captured, so a fetch of the
// configured first-party API origin can be told apart from any other host.
const FETCH_PATTERN = new RegExp(String.raw`\bfetch\(\s*["'\x60]((?:https?:)?\/\/[^"'\x60\s/?#]*)`, 'g');

function originOf(url) {
  try {
    return url ? new URL(url).origin : undefined;
  } catch {
    return undefined;
  }
}

const REFERRER_META = /<meta\s+name="referrer"\s+content="no-referrer"/;
// The magic-link pages (W14d): the token is in the query string, and nothing on the page may read it.
export const MAGIC_LINK_PAGES = ['auth/magic-link/index.html', 'en/auth/magic-link/index.html'];
const QUERY_READ = /\blocation\s*\.\s*search\b|\bURLSearchParams\b|\bsearchParams\b/;
const MAGIC_LINK_ROUTES = ['/auth/*', '/en/auth/*'];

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

const rel = (root, file) => relative(root, file).split('\\').join('/');

export function verifyExport(
  outDir,
  { inviteCode = placeholderInviteCode(), apiOrigin = originOf(process.env.COTRAINING_API_BASE_URL) } = {},
) {
  const problems = [];
  if (!existsSync(outDir)) return [`missing ${outDir}: run next build first`];

  const invitePage = `i/${inviteCode}/index.html`;
  const invitePageEn = `en/i/${inviteCode}/index.html`;
  const invitePages = new Set([invitePage, invitePageEn]);
  const magicPages = new Set(MAGIC_LINK_PAGES);
  for (const [page, lang] of [
    ['index.html', 'da'],
    ['en/index.html', 'en'],
    [invitePage, 'da'],
    [invitePageEn, 'en'],
    [MAGIC_LINK_PAGES[0], 'da'],
    [MAGIC_LINK_PAGES[1], 'en'],
  ]) {
    const path = join(outDir, ...page.split('/'));
    if (!existsSync(path)) {
      problems.push(`missing ${page}`);
      continue;
    }
    const html = readFileSync(path, 'utf8');
    if (!new RegExp(`<html[^>]*\\blang="${lang}"`).test(html)) {
      problems.push(`${page} lacks <html lang="${lang}">`);
    }
    if (invitePages.has(page) || magicPages.has(page)) {
      if (!REFERRER_META.test(html)) problems.push(`${page} lacks <meta name="referrer" content="no-referrer">`);
      for (const tag of ['form', 'iframe']) {
        if (new RegExp(`<${tag}\\b`, 'i').test(html)) problems.push(`${page} contains a <${tag}>`);
      }
    }
    if (magicPages.has(page) && QUERY_READ.test(html)) problems.push(`${page} reads the query string`);
  }

  const appleShape = (label, data) => {
    if (data === undefined) return;
    const d = data?.applinks?.details;
    if (!(Array.isArray(d) && d.length > 0 && Array.isArray(d[0].appIDs))) {
      problems.push(`${label} lacks applinks.details[0].appIDs`);
      return;
    }
    d.forEach((detail, i) => {
      const components = detail?.components;
      for (const component of [INVITE_COMPONENT, AUTH_COMPONENT]) {
        if (!(Array.isArray(components) && components.some((c) => c?.['/'] === component))) {
          problems.push(`${label} lacks the ${component} component in applinks.details[${i}].components`);
        }
      }
    });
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
    for (const [route, page] of [
      ['/i/*', invitePage],
      ['/en/i/*', invitePageEn],
    ]) {
      const rule = Array.isArray(swa.routes) ? swa.routes.find((r) => r.route === route) : undefined;
      if (rule?.rewrite !== `/${page}`) {
        problems.push(`staticwebapp.config.json must rewrite ${route} to /${page}`);
      }
    }
    for (const route of MAGIC_LINK_ROUTES) {
      const rule = Array.isArray(swa.routes) ? swa.routes.find((r) => r.route === route) : undefined;
      if (rule?.headers?.['Referrer-Policy'] !== 'no-referrer' || rule?.headers?.['Cache-Control'] !== 'no-store') {
        problems.push(`staticwebapp.config.json must serve ${route} with Referrer-Policy no-referrer and Cache-Control no-store`);
      }
    }
  }

  for (const file of walk(outDir)) {
    const ext = file.match(/\.(html|js|css)$/)?.[1];
    if (ext === undefined) continue;
    const text = readFileSync(file, 'utf8');
    for (const [kind, types, re] of SOURCE_PATTERNS) {
      if (!types.includes(ext)) continue;
      const m = text.match(re);
      if (m) problems.push(`${rel(outDir, file)}: external ${kind}: ${m[0].slice(0, 120)}`);
    }
    if (ext === 'html' || ext === 'js') {
      for (const m of text.matchAll(FETCH_PATTERN)) {
        const origin = originOf(m[1].startsWith('//') ? `https:${m[1]}` : m[1]);
        if (apiOrigin !== undefined && origin === apiOrigin) continue;
        problems.push(`${rel(outDir, file)}: external fetch: ${m[0].slice(0, 120)}`);
        break;
      }
    }
  }
  return problems;
}

// What the package's own source never uses: the pages set no cookie, store nothing in the browser, send no
// beacon, render no raw HTML and load no third-party script or font.
const FORBIDDEN_SOURCE = [
  ['document.cookie', /\bdocument\s*\.\s*cookie\b/],
  ['localStorage', /\blocalStorage\b/],
  ['sessionStorage', /\bsessionStorage\b/],
  ['sendBeacon', /\bsendBeacon\b/],
  ['dangerouslySetInnerHTML', /\bdangerouslySetInnerHTML\b/],
  ['next/script', /['"]next\/script['"]/],
  ['next/font/google', /['"]next\/font\/google['"]/],
];
const SOURCE_DIRS = ['app', 'components', 'lib'];
// The magic-link page's own source (W14d): a server component that never reads the URL, so the token in the
// query string cannot reach any script.
export const MAGIC_LINK_SOURCES = [
  'components/MagicLinkPage.tsx',
  'app/(da)/auth/magic-link/page.tsx',
  'app/(en)/en/auth/magic-link/page.tsx',
];
const MAGIC_LINK_FORBIDDEN = [
  ["'use client'", /['"]use client['"]/],
  ['location', /\blocation\b/],
  ['searchParams', /\bsearchParams\b|\buseSearchParams\b|\bURLSearchParams\b/],
];

export function verifySource(webRoot = join(HERE, '..')) {
  const problems = [];
  for (const sub of SOURCE_DIRS) {
    const dir = join(webRoot, sub);
    if (!existsSync(dir)) continue;
    for (const file of walk(dir)) {
      if (!/\.(ts|tsx|mjs|js)$/.test(file)) continue;
      const text = readFileSync(file, 'utf8').replace(/\r\n/g, '\n');
      for (const [name, re] of FORBIDDEN_SOURCE) {
        if (re.test(text)) problems.push(`${rel(webRoot, file)}: uses ${name}`);
      }
    }
  }
  for (const file of MAGIC_LINK_SOURCES) {
    const path = join(webRoot, ...file.split('/'));
    // A missing page is verifyExport's finding (the export lacks it); here only what exists is read.
    if (!existsSync(path)) continue;
    // Comments may name what the page does not do; only the code is checked.
    const code = readFileSync(path, 'utf8')
      .replace(/\r\n/g, '\n')
      .replace(/^\s*\/\/.*$/gm, '');
    for (const [name, re] of MAGIC_LINK_FORBIDDEN) {
      if (re.test(code)) problems.push(`${file}: the magic-link page uses ${name}`);
    }
  }
  return problems;
}

// Every field a source text reads from a `preview` or `terms` object (member access, optional chaining, a string
// index, or destructuring) that the public preview does not return. The executable barrier is normalizePreview
// (lib/invite.mjs); this scan is the second line, for the component that renders it.
export function previewFieldAccess(sourceText, allowed = [...PREVIEW_FIELDS, ...TERMS_FIELDS]) {
  const text = sourceText.replace(/\r\n/g, '\n');
  const ok = new Set(allowed);
  const found = new Set();
  const patterns = [
    /\b(?:preview|terms)\s*(?:\?\.|\.)\s*([A-Za-z_$][\w$]*)/g,
    /\b(?:preview|terms)\s*(?:\?\.)?\s*\[\s*['"\x60]([^'"\x60]+)['"\x60]\s*\]/g,
  ];
  for (const re of patterns) for (const m of text.matchAll(re)) found.add(m[1]);
  for (const m of text.matchAll(/\{([^{}]*)\}\s*=\s*(?:preview|terms)\b/g)) {
    for (const part of m[1].split(',')) {
      const name = part.split(':')[0].split('=')[0].replace('...', '').trim();
      if (name !== '') found.add(name);
    }
  }
  return [...found].filter((name) => !ok.has(name)).sort();
}

const isMain = process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url);
if (isMain) {
  const problems = [...verifyExport(join(HERE, '..', 'out')), ...verifySource(join(HERE, '..'))];
  for (const p of problems) console.error(`verify-export: ${p}`);
  if (problems.length > 0) process.exit(1);
  console.log('verify-export: ok');
}
