// Screen 17's snap area in its static form (slice wp8-verify-screen-static): the empty state, a missed snap for each
// reason and a counted snap that cannot be shown, each slot one accessible element with one spoken phrase, in Danish
// and English. Negative controls (D6): no state renders an Image host or any `source`/`uri` prop, the missed plate is
// never red, and the source of the area imports no image, camera or network module.
import { act, render, screen } from '@testing-library/react-native';
import { readFileSync } from 'fs';
import { join } from 'path';

import '../../lib/i18n';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { session, snapSlot } from '../../lib/testing/fixtures';
import { themes } from '../../lib/tokens';
import { SNAPS_PER_SESSION_MAX, SNAPS_PER_SESSION_MIN } from '../pact/rules';
import { SnapSet } from './SnapSet';
import { SNAP_MISSED_REASONS, type SnapArea, snapAreaOf } from './snaps';

const NAME = 'user-synthetic-b';
const LOCALES = [
  ['da', da],
  ['en', en],
] as const;

async function setLocale(locale: 'da' | 'en') {
  await act(async () => {
    await useLocaleStore.getState().setLocale(locale);
  });
}

afterEach(async () => {
  await setLocale('da');
});

/** A catalogue string with its placeholders filled. */
function fill(template: string, vars: Record<string, string | number>): string {
  return template.replace(/\{\{(\w+)\}\}/g, (_, k: string) => String(vars[k]));
}

type Node = { type: string; props: Record<string, unknown>; children: (Node | string)[] | null };

function hostNodes(): Node[] {
  const out: Node[] = [];
  const walk = (n: unknown): void => {
    if (Array.isArray(n)) n.forEach(walk);
    else if (n !== null && typeof n === 'object' && 'type' in n) {
      out.push(n as Node);
      ((n as Node).children ?? []).forEach(walk);
    }
  };
  walk(screen.toJSON());
  return out;
}

function colours(style: unknown): string[] {
  if (Array.isArray(style)) return style.flatMap(colours);
  if (style === null || typeof style !== 'object') return [];
  return Object.entries(style as Record<string, unknown>)
    .filter(([k, v]) => /color/i.test(k) && typeof v === 'string')
    .map(([, v]) => v as string);
}

const RED = new Set([themes.light['danger-solid'], themes.light['danger-surface'], themes.dark['danger-solid'], themes.dark['danger-surface']]);

/** The D6 negative controls, for whatever is on screen. */
function expectNoImageAndNoRed(): void {
  const nodes = hostNodes();
  expect(nodes.length).toBeGreaterThan(0);
  expect(nodes.filter((n) => /image/i.test(n.type)).map((n) => n.type)).toEqual([]);
  expect(nodes.filter((n) => 'source' in n.props || 'uri' in n.props || 'src' in n.props)).toEqual([]);
  expect(nodes.flatMap((n) => colours(n.props.style)).filter((c) => RED.has(c))).toEqual([]);
}

const allMissed: SnapArea = snapAreaOf(session({ snap_count: 0 }), [
  ...SNAP_MISSED_REASONS.map((reason) => snapSlot({ reason })),
  snapSlot({ reason: null }),
]);

describe('SnapSet: the empty state', () => {
  checkEachTest({ header: false });
  it.each(LOCALES)('says there are no snaps, with the pact’s range, and that the partner decides (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<SnapSet area={snapAreaOf(session({ check_in_mode: 'manual' }))} name={NAME} />);
    expect(screen.getByText(c.verify.snaps.title)).toBeTruthy();
    expect(
      screen.getByText(fill(c.verify.snaps.empty, { name: NAME, count: 0, min: SNAPS_PER_SESSION_MIN, max: SNAPS_PER_SESSION_MAX })),
    ).toBeTruthy();
    expect(screen.queryByTestId('verify-snap-1')).toBeNull();
    expectNoImageAndNoRed();
  });
});

describe('SnapSet: missed snaps', () => {
  checkEachTest({ header: false });
  it.each(LOCALES)('draws each missed snap as a plate with its mark and reason in words, one phrase each (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<SnapSet area={allMissed} name={NAME} />);
    const total = SNAP_MISSED_REASONS.length + 1;
    expect(screen.getByText(fill(c.verify.snaps.missed_other, { count: total }))).toBeTruthy();
    const reasons = [...SNAP_MISSED_REASONS.map((r) => c.verify.snaps.reason[r]), c.verify.snaps.reason.other];
    reasons.forEach((reason, i) => {
      const slot = screen.getByTestId(`verify-snap-${i + 1}`);
      expect(slot.props.accessible).toBe(true);
      expect(slot.props.accessibilityLabel).toBe(
        fill(c.verify.snaps.slot, { n: i + 1, total, state: `${c.verify.snaps.missedMark} ${reason}` }),
      );
      expect(screen.getByText(reason)).toBeTruthy();
    });
    expect(screen.getAllByText(c.verify.snaps.missedMark)).toHaveLength(total);
    expect(screen.getAllByTestId('verify-snap-plate-missed')).toHaveLength(total);
    expectNoImageAndNoRed();
  });

  it.each(LOCALES)('says one missed snap in the singular (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<SnapSet area={snapAreaOf(session(), [snapSlot()])} name={NAME} />);
    expect(screen.getByText(fill(c.verify.snaps.missed_one, { count: 1 }))).toBeTruthy();
  });
});

// Rework round 2 (F-M1): on the owner's own session the area never says "you decide"; the partner decides.
const DECIDE = { da: /du bestemmer/i, en: /you decide/i } as const;

describe('SnapSet: the owner’s own session', () => {
  checkEachTest({ header: false });
  it.each(LOCALES)('says no snaps without the decide clause and without a name (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<SnapSet area={snapAreaOf(session({ check_in_mode: 'manual' }))} name={NAME} own />);
    expect(screen.queryAllByText(DECIDE[locale])).toEqual([]);
    expect(
      screen.getByText(fill(c.verify.snaps.emptyOwn, { count: 0, min: SNAPS_PER_SESSION_MIN, max: SNAPS_PER_SESSION_MAX })),
    ).toBeTruthy();
    expect(screen.queryByText(new RegExp(NAME))).toBeNull();
    expectNoImageAndNoRed();
  });

  it.each(LOCALES)('says the missed snaps without the decide clause (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<SnapSet area={allMissed} name={NAME} own />);
    expect(screen.queryAllByText(DECIDE[locale])).toEqual([]);
    expect(screen.getByText(fill(c.verify.snaps.missedOwn_other, { count: SNAP_MISSED_REASONS.length + 1 }))).toBeTruthy();
    expectNoImageAndNoRed();
  });

  it.each(LOCALES)('says one missed snap in the singular, without the decide clause (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<SnapSet area={snapAreaOf(session(), [snapSlot()])} name={NAME} own />);
    expect(screen.queryAllByText(DECIDE[locale])).toEqual([]);
    expect(screen.getByText(fill(c.verify.snaps.missedOwn_one, { count: 1 }))).toBeTruthy();
  });

  it.each(LOCALES)('the partner’s view keeps the decide clause (%s)', async (locale) => {
    await setLocale(locale);
    await render(<SnapSet area={snapAreaOf(session({ check_in_mode: 'manual' }))} name={NAME} />);
    expect(screen.getAllByText(DECIDE[locale])).toHaveLength(1);
  });
});

describe('SnapSet: a partial set', () => {
  checkEachTest({ header: false });
  it.each(LOCALES)('reads a counted snap with no read as couldn’t load, beside the missed ones (%s)', async (locale, c) => {
    await setLocale(locale);
    const area = snapAreaOf(session({ snap_count: 3 }), [
      snapSlot({ reason: 'window_expired' }),
      snapSlot({ reason: 'not_reached' }),
      snapSlot({ kind: 'unavailable' }),
    ]);
    await render(<SnapSet area={area} name={NAME} />);
    expect(screen.getAllByTestId(/^verify-snap-\d$/)).toHaveLength(3);
    expect(screen.getAllByText(c.verify.snaps.unavailable)).toHaveLength(1);
    expect(screen.getByTestId('verify-snap-3').props.accessibilityLabel).toBe(
      fill(c.verify.snaps.slot, { n: 3, total: 3, state: c.verify.snaps.unavailable }),
    );
    expect(screen.getByText(fill(c.verify.snaps.missed_other, { count: 2 }))).toBeTruthy();
    expectNoImageAndNoRed();
  });

  it('shows no missed line when no snap was missed', async () => {
    await render(<SnapSet area={snapAreaOf(session({ snap_count: 2 }))} name={NAME} />);
    expect(screen.getAllByText(da.verify.snaps.unavailable)).toHaveLength(2);
    expect(screen.queryByTestId('verify-snaps-missed')).toBeNull();
    expectNoImageAndNoRed();
  });
});

describe('SnapSet: the D6 source guard', () => {
  /**
   * The source with comments removed and CRLF folded, so a mention in a comment does not count. A small scanner, not a
   * regex: a double slash or a block-comment opener inside a string or template literal is kept, so it cannot hide a
   * token after it on that line (rework round 2, F-m2).
   */
  function strip(text: string): string {
    const src = text.replace(/\r\n/g, '\n');
    let out = '';
    let quote: string | null = null;
    for (let i = 0; i < src.length; i++) {
      const ch = src[i];
      if (quote !== null) {
        out += ch;
        if (ch === '\\') out += src[++i] ?? '';
        else if (ch === quote) quote = null;
      } else if (ch === "'" || ch === '"' || ch === '`') {
        quote = ch;
        out += ch;
      } else if (ch === '/' && src[i + 1] === '/') {
        while (i < src.length && src[i] !== '\n') i++;
        out += '\n';
      } else if (ch === '/' && src[i + 1] === '*') {
        const end = src.indexOf('*/', i + 2);
        i = end < 0 ? src.length : end + 1;
      } else out += ch;
    }
    return out;
  }

  const code = (file: string): string => strip(readFileSync(join(__dirname, file), 'utf8'));

  // `Image\w*` also catches ImageBackground; the network names beyond fetch close F-m1.
  const FORBIDDEN =
    /\bImage\w*|expo-image|expo-camera|expo-av|expo-media|fetch\(|XMLHttpRequest|WebSocket|EventSource|axios|https?:\/\/|lucide|@expo\/vector-icons|lib\/api\/(?!planning)/;

  it.each(['SnapSet.tsx', 'snaps.ts'])('%s imports no image, camera, icon or network module', (file) => {
    expect(code(file).match(FORBIDDEN)).toBeNull();
  });

  it('keeps a double slash inside a string, so a token after it still counts, and drops real comments', () => {
    expect(strip("const a = 'x // y'; Image").match(FORBIDDEN)).not.toBeNull();
    expect(strip('const a = `x /* y`; axios').match(FORBIDDEN)).not.toBeNull();
    expect(strip('// Image in a comment\n/* XMLHttpRequest */ const a = 1;').match(FORBIDDEN)).toBeNull();
    expect(strip("const u = 'https://x'").match(FORBIDDEN)).not.toBeNull();
  });

  it.each(['ImageBackground', 'new XMLHttpRequest()', "import axios from 'axios'", 'new WebSocket(u)'])(
    'refuses %s',
    (text) => {
      expect(FORBIDDEN.test(text)).toBe(true);
    },
  );
});
