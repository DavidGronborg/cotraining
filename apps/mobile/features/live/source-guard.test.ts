// The live feature's source guard (W16b, wp4-mobile-live-client; the recurrence guard for "a realtime client that leaks
// its token or shows what the media pipeline has not delivered"). Reads every source file of features/live/ as text
// (`\r\n` folded, comments dropped, tests skipped), as features/chat/no-realtime.test.ts does, and fails on:
// the runtime socket anywhere but useLive.ts's default factory; any console call (no token, frame or payload text may
// reach a log); a token in a URL or query; a token store of its own (the token comes from useSession.authed only);
// an image, camera or media import (snaps are a seam until the media pipeline); and the app-wide rules (no Animated,
// Modal, hitSlop, numberOfLines); an address literal anywhere but url.ts.
import { readdirSync, readFileSync } from 'fs';
import { join } from 'path';

const APP = join(__dirname, '..', '..');
const FILES = readdirSync(__dirname)
  .filter((n) => /\.tsx?$/.test(n) && !/\.test\.tsx?$/.test(n))
  .map((n) => join(__dirname, n));
const name = (f: string) => f.slice(__dirname.length + 1);

function code(path: string): string {
  return readFileSync(path, 'utf8')
    .replace(/\r\n/g, '\n')
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/(^|[^:])\/\/.*$/gm, '$1');
}

/** Each rule: what it forbids, its pattern, and the files allowed to match it. */
const FORBIDDEN: [string, RegExp, string[]][] = [
  ['the runtime socket', /\bWebSocket\b|\bEventSource\b/, ['useLive.ts']],
  ['a console call', /\bconsole\s*\./, []],
  ['a token in a URL or query', /[?&]token\b|\btoken=|access_token/, []],
  // A plaintext key-value store is refused app-wide by lib/auth/no-async-storage.test.ts, which this file must not name.
  ['a token store of its own', /expo-secure-store|lib\/auth\/tokens|\btokenStore\b/, []],
  ['an image, camera or media import', /expo-(camera|image|image-picker|media-library|av|video)\b|\bImage(Background)?\b|\buri\s*:/, []],
  ['motion', /\bAnimated\b/, []],
  ['a Modal', /\bModal\b/, []],
  ['hitSlop', /\bhitSlop\b/, []],
  ['numberOfLines', /\bnumberOfLines\b/, []],
  ['an address literal', /\b(https?|wss?):\/\//, ['url.ts']],
];

describe('the live feature source', () => {
  it('reads the live files', () => {
    expect(FILES.map(name)).toEqual(expect.arrayContaining(['client.ts', 'frames.ts', 'useLive.ts', 'PartnerLiveScreen.tsx', 'snaps.ts']));
    for (const f of FILES) expect(code(f).length).toBeGreaterThan(0);
  });

  it.each(FORBIDDEN)('has no %s outside its one place', (_what, pattern, allowed) => {
    expect(FILES.filter((f) => !allowed.includes(name(f)) && pattern.test(code(f))).map(name)).toEqual([]);
  });

  it('opens the runtime socket in one place only, the default factory', () => {
    expect(code(join(__dirname, 'useLive.ts')).match(/\bnew WebSocket\(/g)).toHaveLength(1);
  });

  it('is outside the folders whose guards forbid a socket', () => {
    expect(__dirname.startsWith(join(APP, 'features', 'live'))).toBe(true);
  });

  // One sample per pattern that the pattern must catch: a guard that matches nothing passes every file.
  const SAMPLES: Record<string, string[]> = {
    'the runtime socket': ["new WebSocket('wss://x')", "new EventSource('/x')"],
    'a console call': ["console.log('x')", 'console.warn(err)', 'console .error(e)'],
    'a token in a URL or query': ['`${url}?token=${t}`', "url + '&token=' + t", 'access_token'],
    'a token store of its own': ["from 'expo-secure-store'", "from '../../lib/auth/tokens'", 'tokenStore.loadTokens()'],
    'an image, camera or media import': ["from 'expo-image'", "from 'expo-camera'", '<Image source={s} />', "{ uri: 'x' }"],
    motion: ['Animated.timing(v, {})'],
    'a Modal': ['<Modal visible>'],
    hitSlop: ['hitSlop={8}'],
    numberOfLines: ['numberOfLines={1}'],
    'an address literal': ["'http://x'", "'https://x'", "'ws://x'", "'wss://x'"],
  };
  // What the guard must let through: the feature's own forms that are not the thing forbidden.
  const ALLOWED = ["{ type: 'auth', token }", 'token: () => authed((bearer) => Promise.resolve(bearer))', 'PartnerSnapItem', 'topicKey'];

  it.each(FORBIDDEN)('the guard catches %s (negative control)', (what, pattern) => {
    const samples = SAMPLES[what] ?? [];
    expect(samples.length).toBeGreaterThan(0);
    for (const sample of samples) expect([sample, pattern.test(sample)]).toEqual([sample, true]);
  });

  it('the guard lets the allowed forms through, and drops comments', () => {
    for (const sample of ALLOWED) expect(FORBIDDEN.filter(([, p]) => p.test(sample)).map(([w]) => [sample, w])).toEqual([]);
    expect(code(__filename).includes('// The live')).toBe(false);
  });
});
