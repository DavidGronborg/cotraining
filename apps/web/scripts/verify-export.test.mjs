// A minimal synthetic export in a temp directory: the good tree passes, and each negative names its cause.
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, rmSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { afterEach, beforeEach, test } from 'node:test';

import { placeholderInviteCode, verifyExport } from './verify-export.mjs';
import { writeAssociation } from './write-association.mjs';

let dir;

function put(rel, text) {
  const p = join(dir, ...rel.split('/'));
  mkdirSync(dirname(p), { recursive: true });
  writeFileSync(p, text);
}

const page = (lang, body = '') =>
  `<!DOCTYPE html><html lang="${lang}"><head><script src="/_next/static/chunks/main.js" async=""></script></head><body>${body}</body></html>`;

beforeEach(() => {
  dir = mkdtempSync(join(tmpdir(), 'cotraining-web-export-'));
  put('index.html', page('da', '<a href="https://www.w3.org/2000/svg">plain link text is allowed</a>'));
  put('en/index.html', page('en'));
  put('i/placeholder/index.html', page('da'));
  put('_next/static/chunks/main.js', 'var u="https://react.dev/errors/";var n="https://nextjs.org/docs";var t=new URL("https://a@b").username;');
  put('_next/static/css/app.css', 'body{color:red}');
  put(
    'staticwebapp.config.json',
    JSON.stringify({ routes: [{ route: '/i/*', rewrite: '/i/placeholder/index.html' }] }),
  );
  writeAssociation(dir, {});
});

afterEach(() => rmSync(dir, { recursive: true, force: true }));

test('the placeholder code is read from lib/site.ts', () => {
  assert.equal(placeholderInviteCode(), 'placeholder');
});

test('a complete synthetic export passes', () => {
  assert.deepEqual(verifyExport(dir), []);
});

test('a missing English landing is named', () => {
  unlinkSync(join(dir, 'en', 'index.html'));
  assert.ok(verifyExport(dir).some((p) => p.includes('missing en/index.html')));
});

test('a wrong <html lang> is named', () => {
  put('en/index.html', page('da'));
  assert.ok(verifyExport(dir).some((p) => p.includes('en/index.html lacks <html lang="en">')));
});

test('a missing assetlinks.json is named', () => {
  unlinkSync(join(dir, '.well-known', 'assetlinks.json'));
  assert.ok(verifyExport(dir).some((p) => p.includes('missing .well-known/assetlinks.json')));
});

test('a missing invite placeholder is named', () => {
  unlinkSync(join(dir, 'i', 'placeholder', 'index.html'));
  assert.ok(verifyExport(dir).some((p) => p.includes('missing i/placeholder/index.html')));
});

test('a third-party script source fails', () => {
  put('index.html', page('da', '<script src="https://analytics.example.invalid/a.js"></script>'));
  assert.ok(verifyExport(dir).some((p) => p.startsWith('index.html: external script source')));
});

test('a protocol-relative stylesheet and a CSS import fail', () => {
  put('en/index.html', page('en', '<link rel="stylesheet" href="//cdn.example.invalid/a.css">'));
  put('_next/static/css/app.css', '@import url("https://fonts.example.invalid/f.css");');
  const problems = verifyExport(dir);
  assert.ok(problems.some((p) => p.startsWith('en/index.html: external link source')));
  assert.ok(problems.some((p) => p.includes('app.css: external CSS import')));
});

test('a fetch of another host in a bundle fails', () => {
  put('_next/static/chunks/main.js', 'fetch("https://collect.example.invalid/e")');
  assert.ok(verifyExport(dir).some((p) => p.includes('main.js: external fetch')));
});

test('a rewrite to another target is named', () => {
  put('staticwebapp.config.json', JSON.stringify({ routes: [{ route: '/i/*', rewrite: '/index.html' }] }));
  assert.ok(verifyExport(dir).some((p) => p.includes('must rewrite /i/* to /i/placeholder/index.html')));
});

test('a missing export directory is named', () => {
  assert.ok(verifyExport(join(dir, 'nope'))[0].includes('run next build first'));
});
