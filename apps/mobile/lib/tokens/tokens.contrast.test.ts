// WCAG AA over every text/background and boundary pair the design names (SPEC AC-8.2), in both themes,
// on the converted sRGB values the app renders. Sources: the platform's prototypes/duo/contrast.md (both
// tables), DESIGN-SYSTEM section 2 ("one on-colour per solid") and the pairs lib/theme.ts consumers use.
// A new token pair is added here, not eyeballed (DESIGN-SYSTEM section 3). Never lower a threshold to pass.
import { contrastRatio, themes, tokenNames, type ThemeName, type TokenName } from './index';

type Kind = 'text' | 'ui';
type Pair = { fg: TokenName; bg: TokenName; kind: Kind; themes: readonly ThemeName[]; why: string };

/** WCAG 2.x AA: 4.5:1 for body text, 3:1 for UI boundaries. No pair here is large text. */
const threshold: Record<Kind, number> = { text: 4.5, ui: 3 };

const BOTH: readonly ThemeName[] = ['light', 'dark'];

const pairs: readonly Pair[] = [
  // contrast.md, first table
  { fg: 'ink', bg: 'surface-page', kind: 'text', themes: BOTH, why: 'ink on page' },
  { fg: 'ink-soft', bg: 'surface-page', kind: 'text', themes: BOTH, why: 'ink-soft on page' },
  { fg: 'ink-soft', bg: 'stage', kind: 'text', themes: BOTH, why: 'ink-soft on stage' },
  { fg: 'ink', bg: 'stage-far', kind: 'text', themes: BOTH, why: 'ink on stage-far' },
  { fg: 'on-band', bg: 'band', kind: 'text', themes: BOTH, why: 'on-band on band; also the milestone halo (a UI line, held to the text bar)' },
  { fg: 'on-you', bg: 'you', kind: 'text', themes: BOTH, why: 'on-you on you' },
  { fg: 'partner', bg: 'surface-page', kind: 'text', themes: BOTH, why: 'partner text on page' },
  { fg: 'partner', bg: 'partner-soft', kind: 'text', themes: BOTH, why: 'partner text on partner-soft' },
  { fg: 'tag-ink', bg: 'tag-paper', kind: 'text', themes: BOTH, why: 'tag-ink on tag-paper' },
  { fg: 'lens-ink', bg: 'lens', kind: 'text', themes: BOTH, why: 'lens-ink on lens' },
  { fg: 'ink', bg: 'key-face', kind: 'text', themes: BOTH, why: 'ink on the raised key' },
  { fg: 'band-edge', bg: 'surface-page', kind: 'ui', themes: BOTH, why: 'band-edge boundary vs page' },
  { fg: 'key-ring', bg: 'surface-page', kind: 'ui', themes: BOTH, why: 'key-ring boundary vs page' },
  // contrast.md, round 4
  { fg: 'on-live', bg: 'live', kind: 'text', themes: BOTH, why: 'camera-live pill, Snap key' },
  { fg: 'ink', bg: 'live-soft', kind: 'text', themes: BOTH, why: 'error row' },
  { fg: 'live', bg: 'surface-page', kind: 'ui', themes: BOTH, why: 'live border vs page (error row)' },
  { fg: 'ink', bg: 'rescue-soft', kind: 'text', themes: BOTH, why: 'missed chip, at-risk streak' },
  { fg: 'ink', bg: 'band-glow', kind: 'text', themes: BOTH, why: 'alive streak chip' },
  { fg: 'ink', bg: 'you-soft', kind: 'text', themes: BOTH, why: 'my chat bubble' },
  { fg: 'ink', bg: 'partner-soft', kind: 'text', themes: BOTH, why: 'partner chat bubble' },
  { fg: 'ink', bg: 'stage', kind: 'text', themes: BOTH, why: 'consent rows, streak list' },
  { fg: 'ink', bg: 'border-subtle', kind: 'text', themes: BOTH, why: 'missed slot stripes' },
  { fg: 'live', bg: 'lens', kind: 'ui', themes: ['dark'], why: 'live ring vs lens (variant B frame)' },
  { fg: 'lens-ink', bg: 'lens-2', kind: 'text', themes: BOTH, why: 'variant B slots' },
  // DESIGN-SYSTEM section 2 and the lib/theme.ts consumers
  { fg: 'text-on-solid', bg: 'action-solid', kind: 'text', themes: BOTH, why: 'the primary key label' },
  { fg: 'text-on-solid', bg: 'ink', kind: 'text', themes: BOTH, why: 'theme.color.onSolid on theme.color.ink' },
  { fg: 'text-primary', bg: 'surface-page', kind: 'text', themes: BOTH, why: 'body text on page' },
  { fg: 'text-secondary', bg: 'surface-page', kind: 'text', themes: BOTH, why: 'secondary text on page' },
  // Status as theme.ts uses it: light only (theme.ts exports the light theme; status has no dark value).
  { fg: 'success-solid', bg: 'surface-page', kind: 'text', themes: ['light'], why: 'theme.color.ok on ground' },
  { fg: 'danger-solid', bg: 'surface-page', kind: 'text', themes: ['light'], why: 'theme.color.error on ground' },
  // W3 shared components (components/)
  { fg: 'ink-soft', bg: 'surface-sunken', kind: 'text', themes: BOTH, why: 'lost streak chip, camera off pill' },
  { fg: 'text-secondary', bg: 'surface-raised', kind: 'text', themes: BOTH, why: 'inactive tab label' },
  { fg: 'ink', bg: 'surface-raised', kind: 'text', themes: BOTH, why: 'active tab marker and label' },
  { fg: 'partner', bg: 'surface-raised', kind: 'ui', themes: BOTH, why: 'partner avatar ring' },
  { fg: 'you-edge', bg: 'surface-page', kind: 'ui', themes: BOTH, why: 'you avatar ring vs page' },
  { fg: 'rescue', bg: 'rescue-soft', kind: 'ui', themes: BOTH, why: 'at-risk ring, drawn on the rescue-soft chip' },
];

const rows = pairs.flatMap((p) =>
  p.themes.map((t) => ({ ...p, theme: t, ratio: contrastRatio(themes[t][p.fg], themes[t][p.bg]) })),
);

describe('the pair table', () => {
  it('names only tokens that exist', () => {
    const known = new Set<string>(tokenNames);
    for (const p of pairs) {
      expect(known.has(p.fg)).toBe(true);
      expect(known.has(p.bg)).toBe(true);
    }
  });

  it('has no duplicate (fg, bg, theme)', () => {
    const keys = rows.map((r) => `${r.fg}|${r.bg}|${r.theme}`);
    expect(new Set(keys).size).toBe(keys.length);
  });

  it('pairs only opaque colours', () => {
    for (const r of rows) {
      expect(themes[r.theme][r.fg]).toMatch(/^#/);
      expect(themes[r.theme][r.bg]).toMatch(/^#/);
    }
  });
});

describe.each(['light', 'dark'] as const)('WCAG AA, %s theme', (theme) => {
  const mine = rows.filter((r) => r.theme === theme);
  it.each(mine.map((r) => [`${r.fg} on ${r.bg} (${r.kind}, ${r.why}) ${r.ratio.toFixed(2)}:1`, r] as const))(
    '%s',
    (_name, r) => {
      expect(r.ratio).toBeGreaterThanOrEqual(threshold[r.kind]);
    },
  );
});

describe("cross-check against contrast.md's own computation", () => {
  const reference: [fg: TokenName, bg: TokenName, theme: ThemeName, ratio: number][] = [
    ['ink', 'surface-page', 'light', 14.03],
    ['ink', 'surface-page', 'dark', 16.01],
    ['lens-ink', 'lens', 'light', 17.72],
    ['on-live', 'live', 'light', 5.9],
    ['key-ring', 'surface-page', 'dark', 3.57],
  ];
  it.each(reference)('%s on %s (%s) is within 0.1 of %d', (fg, bg, theme, ratio) => {
    expect(Math.abs(contrastRatio(themes[theme][fg], themes[theme][bg]) - ratio)).toBeLessThanOrEqual(0.1);
  });
});
