// A minimal synthetic export in a temp directory: the good tree passes, and each negative names its cause.
// Then the invite page's logic (lib/invite.mjs) and the field control against the API contract. Synthetic values
// only; no test calls the API or any other host.
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, unlinkSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { afterEach, beforeEach, test } from 'node:test';
import { fileURLToPath } from 'node:url';

import {
  INVITE_CODE,
  PREVIEW_FIELDS,
  TERMS_FIELDS,
  deepLinks,
  normalizePreview,
  parseInviteCode,
  previewFields,
  previewState,
  previewUrl,
  readWebConfig,
} from '../lib/invite.mjs';
import { placeholderInviteCode, previewFieldAccess, verifyExport, verifySource } from './verify-export.mjs';
import { writeAssociation } from './write-association.mjs';

const HERE = dirname(fileURLToPath(import.meta.url));
const WEB_ROOT = join(HERE, '..');
const lf = (text) => text.replace(/\r\n/g, '\n');

// The default first-party origin comes from the environment; these tests pass it explicitly.
delete process.env.COTRAINING_API_BASE_URL;

let dir;

function put(rel, text) {
  const p = join(dir, ...rel.split('/'));
  mkdirSync(dirname(p), { recursive: true });
  writeFileSync(p, text);
}

const page = (lang, body = '', head = '') =>
  `<!DOCTYPE html><html lang="${lang}"><head>${head}<script src="/_next/static/chunks/main.js" async=""></script></head><body>${body}</body></html>`;
const REFERRER = '<meta name="referrer" content="no-referrer"/>';
const invite = (lang, body = '') => page(lang, body, REFERRER);
const ROUTES = [
  { route: '/en/i/*', rewrite: '/en/i/placeholder/index.html' },
  { route: '/i/*', rewrite: '/i/placeholder/index.html' },
];

beforeEach(() => {
  dir = mkdtempSync(join(tmpdir(), 'cotraining-web-export-'));
  put('index.html', page('da', '<a href="https://www.w3.org/2000/svg">plain link text is allowed</a>'));
  put('en/index.html', page('en'));
  put('i/placeholder/index.html', invite('da'));
  put('en/i/placeholder/index.html', invite('en'));
  put('_next/static/chunks/main.js', 'var u="https://react.dev/errors/";var n="https://nextjs.org/docs";var t=new URL("https://a@b").username;');
  put('_next/static/css/app.css', 'body{color:red}');
  put(
    'staticwebapp.config.json',
    JSON.stringify({ routes: ROUTES }),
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
  put('staticwebapp.config.json', JSON.stringify({ routes: [ROUTES[0], { route: '/i/*', rewrite: '/index.html' }] }));
  assert.ok(verifyExport(dir).some((p) => p.includes('must rewrite /i/* to /i/placeholder/index.html')));
});

test('a missing export directory is named', () => {
  assert.ok(verifyExport(join(dir, 'nope'))[0].includes('run next build first'));
});

// --- The invite pages and the association path (W5, slice wp0-web-invite-links) ---

for (const appleFile of ['.well-known/apple-app-site-association', 'apple-app-site-association']) {
  for (const [what, components] of [
    ['no components', []],
    ['another path', [{ '/': '/other/*' }]],
  ]) {
    test(`negative control 1: ${appleFile} with ${what} lacks the /i/* path and fails`, () => {
      put(appleFile, JSON.stringify({ applinks: { details: [{ appIDs: [], components }] } }));
      const problems = verifyExport(dir);
      assert.ok(
        problems.includes(`${appleFile} lacks the /i/* component in applinks.details[0].components`),
        problems.join('\n'),
      );
    });
  }
}

test('a second Apple detail without the /i/* path is named by its index', () => {
  put(
    'apple-app-site-association',
    JSON.stringify({ applinks: { details: [{ appIDs: [], components: [{ '/': '/i/*' }] }, { appIDs: [] }] } }),
  );
  assert.ok(verifyExport(dir).includes('apple-app-site-association lacks the /i/* component in applinks.details[1].components'));
});

test('a missing English invite page is named', () => {
  unlinkSync(join(dir, 'en', 'i', 'placeholder', 'index.html'));
  assert.ok(verifyExport(dir).includes('missing en/i/placeholder/index.html'));
});

test('an English invite page with the wrong <html lang> is named', () => {
  put('en/i/placeholder/index.html', invite('da'));
  assert.ok(verifyExport(dir).includes('en/i/placeholder/index.html lacks <html lang="en">'));
});

test('a missing /en/i/* rewrite is named', () => {
  put('staticwebapp.config.json', JSON.stringify({ routes: [ROUTES[1]] }));
  assert.ok(verifyExport(dir).includes('staticwebapp.config.json must rewrite /en/i/* to /en/i/placeholder/index.html'));
});

test('an invite page without the no-referrer meta is named', () => {
  put('i/placeholder/index.html', page('da'));
  assert.ok(verifyExport(dir).includes('i/placeholder/index.html lacks <meta name="referrer" content="no-referrer">'));
});

test('a <form> or an <iframe> in an invite page fails', () => {
  put('i/placeholder/index.html', invite('da', '<form action="/x"></form>'));
  put('en/i/placeholder/index.html', invite('en', '<iframe src="/x"></iframe>'));
  const problems = verifyExport(dir);
  assert.ok(problems.includes('i/placeholder/index.html contains a <form>'));
  assert.ok(problems.includes('en/i/placeholder/index.html contains a <iframe>'));
});

test('a fetch of the configured API origin passes; without it, or to another host, it fails', () => {
  const apiOrigin = 'https://api.synthetic.example.invalid';
  put('_next/static/chunks/main.js', 'fetch("https://api.synthetic.example.invalid/v1/invites/")');
  assert.deepEqual(verifyExport(dir, { apiOrigin }), []);
  assert.ok(verifyExport(dir).some((p) => p.includes('main.js: external fetch')));
  put('_next/static/chunks/main.js', 'fetch("https://api.synthetic.example.invalid/v1/");fetch("https://collect.example.invalid/e")');
  const problems = verifyExport(dir, { apiOrigin });
  assert.ok(problems.some((p) => p.includes('main.js: external fetch') && p.includes('collect.example.invalid')));
});

test('verifySource passes on the package source', () => {
  assert.deepEqual(verifySource(WEB_ROOT), []);
});

test('verifySource names a file that uses browser storage or a cookie', () => {
  put('components/Bad.tsx', 'export const a = () => localStorage.setItem("k", "v");');
  put('lib/bad.mjs', 'document.cookie = "a=b";');
  assert.deepEqual(verifySource(dir).sort(), ['components/Bad.tsx: uses localStorage', 'lib/bad.mjs: uses document.cookie']);
});

// --- The invite logic ---

test('parseInviteCode reads the code and the locale from both paths', () => {
  assert.deepEqual(parseInviteCode('/i/pact-demo-1'), { code: 'pact-demo-1', locale: 'da' });
  assert.deepEqual(parseInviteCode('/i/pact-demo-1/'), { code: 'pact-demo-1', locale: 'da' });
  assert.deepEqual(parseInviteCode('/en/i/Ab_9-x/'), { code: 'Ab_9-x', locale: 'en' });
  assert.ok(parseInviteCode(`/i/${'a'.repeat(200)}`));
});

for (const bad of ['/i/placeholder/', '/en/i/placeholder', `/i/${'a'.repeat(201)}`, '/i/../x', '/i/a%2Fb', '/i/', '/i//', '/x/abc', '/i/a/b', '']) {
  test(`parseInviteCode refuses ${JSON.stringify(bad.length > 40 ? `${bad.slice(0, 12)}...` : bad)}`, () => {
    assert.equal(parseInviteCode(bad), undefined);
  });
}

test('INVITE_CODE is the API alphabet with its 200-character cap', () => {
  assert.ok(INVITE_CODE.test('a'.repeat(200)));
  assert.ok(!INVITE_CODE.test('a'.repeat(201)));
});

test('previewState maps each status the API can answer', () => {
  for (const [status, state] of [
    [200, 'ready'],
    [404, 'invalid'],
    [422, 'invalid'],
    [429, 'busy'],
    [500, 'unreachable'],
    [503, 'unreachable'],
    [0, 'unreachable'],
  ]) {
    assert.equal(previewState(status), state, String(status));
  }
});

test('previewUrl encodes the code, keeps a base path and needs a base', () => {
  assert.equal(previewUrl('https://api.synthetic.example.invalid', 'pact-demo-1'), 'https://api.synthetic.example.invalid/v1/invites/pact-demo-1');
  assert.equal(previewUrl('https://api.synthetic.example.invalid/base/', 'a b'), 'https://api.synthetic.example.invalid/base/v1/invites/a%20b');
  assert.equal(previewUrl('http://localhost:4710', 'x'), 'http://localhost:4710/v1/invites/x');
  assert.equal(previewUrl('', 'x'), undefined);
  assert.equal(previewUrl(undefined, 'x'), undefined);
});

test('deepLinks builds the app scheme and the universal link from the page origin', () => {
  assert.deepEqual(deepLinks('pact-demo-1', 'https://web.synthetic.example.invalid'), {
    app: 'cotraining://i/pact-demo-1',
    universal: 'https://web.synthetic.example.invalid/i/pact-demo-1',
  });
});

test('readWebConfig: unset is empty, https and localhost http are accepted', () => {
  assert.deepEqual(readWebConfig({}), { apiBaseUrl: '', getAppUrl: '' });
  assert.deepEqual(
    readWebConfig({ COTRAINING_API_BASE_URL: ' https://api.synthetic.example.invalid ', COTRAINING_GET_APP_URL: 'https://get.synthetic.example.invalid/app' }),
    { apiBaseUrl: 'https://api.synthetic.example.invalid', getAppUrl: 'https://get.synthetic.example.invalid/app' },
  );
  assert.equal(readWebConfig({ COTRAINING_API_BASE_URL: 'http://localhost:4710' }).apiBaseUrl, 'http://localhost:4710');
  assert.equal(readWebConfig({ COTRAINING_API_BASE_URL: 'http://127.0.0.1:4710' }).apiBaseUrl, 'http://127.0.0.1:4710');
});

// Joined at run time so the secret scan's credential-URL rule does not read a synthetic test value as a credential.
const withCredentials = (host) => ['https://user-synthetic-a', `pw-synthetic@${host}`].join(':');

for (const [name, env, variable, value] of [
  ['plain http on another host', { COTRAINING_API_BASE_URL: 'http://synthetic-value.example.invalid' }, 'COTRAINING_API_BASE_URL', 'synthetic-value'],
  ['credentials in the API URL', { COTRAINING_API_BASE_URL: withCredentials('api.example.invalid') }, 'COTRAINING_API_BASE_URL', 'pw-synthetic'],
  ['a query on the API URL', { COTRAINING_API_BASE_URL: 'https://api.example.invalid/?k=synthetic-value' }, 'COTRAINING_API_BASE_URL', 'synthetic-value'],
  ['not a URL', { COTRAINING_API_BASE_URL: 'synthetic-value-not-a-url' }, 'COTRAINING_API_BASE_URL', 'synthetic-value-not-a-url'],
  ['an http get-the-app link', { COTRAINING_GET_APP_URL: 'http://synthetic-value.example.invalid' }, 'COTRAINING_GET_APP_URL', 'synthetic-value'],
  ['credentials in the get-the-app link', { COTRAINING_GET_APP_URL: withCredentials('get.example.invalid') }, 'COTRAINING_GET_APP_URL', 'pw-synthetic'],
]) {
  test(`readWebConfig refuses ${name}, naming the variable and never the value`, () => {
    assert.throws(
      () => readWebConfig(env),
      (err) => err.message.includes(variable) && !err.message.includes(value),
    );
  });
}

test('readWebConfig strict refuses an unset API base URL', () => {
  assert.throws(() => readWebConfig({}, { strict: true }), /COTRAINING_API_BASE_URL is not set/);
  assert.equal(readWebConfig({ COTRAINING_API_BASE_URL: 'https://api.synthetic.example.invalid' }, { strict: true }).getAppUrl, '');
});

// --- Negative control 2: the page renders only what the public preview returns ---

const contract = JSON.parse(readFileSync(join(WEB_ROOT, '..', '..', 'packages', 'contracts', 'openapi.json'), 'utf8'));
const schemas = contract.components.schemas;
const VALID = {
  inviter_display_name: 'user-synthetic-a',
  reliability: 87,
  terms: { length_weeks: 6, forfeit_text: 'Synthetic forfeit: buy the coffee.' },
};

test('PREVIEW_FIELDS and TERMS_FIELDS are the contract properties', () => {
  assert.deepEqual([...PREVIEW_FIELDS].sort(), Object.keys(schemas.InvitePreviewResponse.properties).sort());
  assert.deepEqual([...TERMS_FIELDS].sort(), Object.keys(schemas.ProposedTermsResponse.properties).sort());
  assert.equal(schemas.InvitePreviewResponse.properties.terms.$ref, '#/components/schemas/ProposedTermsResponse');
});

test('normalizePreview drops a field the preview does not return, and previewFields lists only contract fields', () => {
  const preview = normalizePreview({
    ...VALID,
    inviter_email: 'user-synthetic-a@example.invalid',
    terms: { ...VALID.terms, stake_eur: 10 },
  });
  assert.deepEqual(Object.keys(preview).sort(), [...PREVIEW_FIELDS].sort());
  assert.deepEqual(Object.keys(preview.terms).sort(), [...TERMS_FIELDS].sort());
  const allowed = new Set([...PREVIEW_FIELDS.filter((f) => f !== 'terms'), ...TERMS_FIELDS.map((f) => `terms.${f}`)]);
  const fields = previewFields(preview);
  assert.deepEqual(fields.map((f) => f.key), ['inviter_display_name', 'reliability', 'terms.length_weeks', 'terms.forfeit_text']);
  assert.ok(fields.every((f) => allowed.has(f.key)));
  assert.ok(!JSON.stringify(fields).includes('example.invalid'));
});

test('previewFields leaves out a null forfeit and keeps a null name', () => {
  const fields = previewFields(normalizePreview({ ...VALID, inviter_display_name: null, terms: { length_weeks: 4, forfeit_text: null } }));
  assert.deepEqual(fields, [
    { key: 'inviter_display_name', value: null },
    { key: 'reliability', value: 87 },
    { key: 'terms.length_weeks', value: 4 },
  ]);
});

for (const [name, json] of [
  ['a missing terms object', { ...VALID, terms: undefined }],
  ['a string reliability', { ...VALID, reliability: '87' }],
  ['a fractional length', { ...VALID, terms: { ...VALID.terms, length_weeks: 1.5 } }],
  ['a numeric name', { ...VALID, inviter_display_name: 5 }],
  ['an array', [VALID]],
  ['null', null],
]) {
  test(`normalizePreview refuses ${name}`, () => {
    assert.equal(normalizePreview(json), undefined);
  });
}

test('negative control 2: InvitePage reads no field the preview does not return, and a patched copy that does is caught', () => {
  const source = lf(readFileSync(join(WEB_ROOT, 'components', 'InvitePage.tsx'), 'utf8'));
  assert.deepEqual(previewFieldAccess(source), []);
  assert.match(source, /previewFields\(preview\)/);
  const patched = source.replace('<dl>', '<dl><dd>{preview.inviter_email}</dd>');
  assert.notEqual(patched, source, 'the patch must apply');
  assert.deepEqual(previewFieldAccess(patched), ['inviter_email']);
  assert.deepEqual(previewFieldAccess('const { inviter_email, reliability } = preview; x = terms?.["stake"];'), ['inviter_email', 'stake']);
});
