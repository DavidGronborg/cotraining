// The chat's source guard (W13a, wp4b-mobile-chat; D6, cotraining-D11): the pair chat loads on open, on pull and after
// a write, never on a timer, a focus or app-state event, or a socket, and it holds no camera, media or push code. Reads
// every source file of features/chat/ and lib/api/chat.ts as text (`\r\n` folded, comments dropped, tests skipped), as
// lib/live's guard does, and fails on a forbidden name. Also the app-wide rules the chat must keep: no Animated, no
// Modal, no hitSlop, no numberOfLines, no polling cursor and no message report target (the API has none yet).
import { readdirSync, readFileSync } from 'fs';
import { join } from 'path';

const APP = join(__dirname, '..', '..');
const FILES = [
  ...readdirSync(__dirname)
    .filter((n) => /\.tsx?$/.test(n) && !/\.test\.tsx?$/.test(n))
    .map((n) => join(__dirname, n)),
  join(APP, 'lib', 'api', 'chat.ts'),
];

function code(path: string): string {
  return readFileSync(path, 'utf8')
    .replace(/\r\n/g, '\n')
    .replace(/\/\*[\s\S]*?\*\//g, '')
    .replace(/(^|[^:])\/\/.*$/gm, '$1');
}

const FORBIDDEN: [string, RegExp][] = [
  ['a timer', /\bset(Interval|Timeout)\b/],
  ['a polling interval', /\brefetchInterval\b/],
  ['a focus or reconnect refetch', /\brefetchOn(WindowFocus|Reconnect)\s*:(?!\s*false\b)|\b(focusManager|onlineManager)\b/],
  ['an app-state listener', /\bAppState\b/],
  ['a socket', /\bWebSocket\b|\bEventSource\b/],
  ['camera, media or push', /expo-(camera|image-picker|media-library|notifications|av)\b/],
  ['motion', /\bAnimated\b/],
  ['a Modal', /\bModal\b/],
  ['hitSlop', /\bhitSlop\b/],
  ['numberOfLines', /\bnumberOfLines\b/],
  ['the polling cursor', /['"`]after['"`]|\bafter\s*[:=]/],
  ['a report target other than the profile', /chat-message-report|targetKind=(?!"profile")/],
];

describe('the chat source holds no timer, polling or realtime path', () => {
  it('reads the chat files', () => {
    expect(FILES.length).toBeGreaterThanOrEqual(7);
    for (const f of FILES) expect(code(f).length).toBeGreaterThan(0);
  });

  it.each(FORBIDDEN)('has no %s', (_what, pattern) => {
    expect(FILES.filter((f) => pattern.test(code(f))).map((f) => f.slice(APP.length + 1))).toEqual([]);
  });

  // One sample per pattern that the pattern must catch (review F-m3): a guard that matches nothing passes every file.
  const SAMPLES: Record<string, string[]> = {
    'a timer': ['setInterval(f, 1)', 'setTimeout(f, 1)'],
    'a polling interval': ['refetchInterval: 1000'],
    'a focus or reconnect refetch': ['refetchOnWindowFocus: true', "refetchOnReconnect: 'always'", 'focusManager.setFocused(true)', 'onlineManager'],
    'an app-state listener': ["AppState.addEventListener('change', f)"],
    'a socket': ["new WebSocket('wss://x')", "new EventSource('/x')"],
    'camera, media or push': ["from 'expo-camera'", "from 'expo-image-picker'", "from 'expo-media-library'", "from 'expo-notifications'", "from 'expo-av'"],
    motion: ['Animated.timing(v, {})'],
    'a Modal': ['<Modal visible>'],
    hitSlop: ['hitSlop={8}'],
    numberOfLines: ['numberOfLines={1}'],
    'the polling cursor': ['{ after: cursor }', "'after'", 'after = cursor'],
    'a report target other than the profile': ['testID="chat-message-report-m1"', 'targetKind="message"'],
  };
  // What the guard must let through: the chat's own forms that are not the thing forbidden.
  const ALLOWED = ['refetchOnWindowFocus: false', 'refetchOnReconnect: false', 'targetKind="profile"', 'afterEach', 'older'];

  it.each(FORBIDDEN)('the guard catches %s (negative control)', (what, pattern) => {
    const samples = SAMPLES[what] ?? [];
    expect(samples.length).toBeGreaterThan(0);
    for (const sample of samples) expect([sample, pattern.test(sample)]).toEqual([sample, true]);
  });

  it('the guard lets the allowed forms through, and drops comments', () => {
    for (const sample of ALLOWED) expect(FORBIDDEN.filter(([, p]) => p.test(sample)).map(([w]) => [sample, w])).toEqual([]);
    expect(code(__filename).includes('// The chat')).toBe(false);
  });
});
