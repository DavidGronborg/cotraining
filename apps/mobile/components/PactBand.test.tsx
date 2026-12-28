import { act, render, screen } from '@testing-library/react-native';
import { AccessibilityInfo, StyleSheet } from 'react-native';

import '../lib/i18n';
import { checkEachTest } from '../lib/testing/a11y';
import { useLocaleStore } from '../lib/i18n/locale-store';
import { themes } from '../lib/tokens';
import { PactBand, STREAK_STATES, StreakChip, type StreakProps, type StreakState } from './PactBand';

afterEach(async () => {
  jest.restoreAllMocks();
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

/** The host element types in the rendered tree (an Image would be a photo or a raster mark). */
function hostTypes(): string[] {
  const out: string[] = [];
  const walk = (node: unknown): void => {
    if (Array.isArray(node)) return node.forEach(walk);
    if (node && typeof node === 'object' && 'type' in node) {
      out.push(String((node as { type: unknown }).type));
      walk((node as { children?: unknown }).children);
    }
  };
  walk(screen.toJSON());
  return out;
}

const marks = ['pact-ring', 'pact-repair', 'pact-strike', 'pact-halo'] as const;

const cases: [StreakProps, string, (typeof marks)[number] | null][] = [
  [{ state: 'building', weeks: 3 }, 'Båndet holder, 3 uger', null],
  [{ state: 'at_risk', weeks: 3, hoursLeft: 5 }, 'I fare, 3 uger, 5 timer tilbage', 'pact-ring'],
  [{ state: 'rescued', weeks: 4 }, 'Reddet, 4 uger', 'pact-repair'],
  [{ state: 'lost', weeks: 0 }, 'Ingens skyld, 0 uger', 'pact-strike'],
  [{ state: 'milestone', weeks: 8 }, 'Milepæl, 8 uger', 'pact-halo'],
];

describe.each([
  ['StreakChip', StreakChip],
  ['PactBand', PactBand],
] as const)('%s (AC-6.7, UX-SPEC 10)', (_name, Component) => {
  checkEachTest({ header: false });
  it.each(cases)('draws %j with its words and its own mark', async (props, label, mark) => {
    await render(<Component {...props} />);
    expect(screen.getByLabelText(label)).toBeTruthy();
    for (const m of marks) expect(screen.queryByTestId(m) !== null).toBe(m === mark);
    expect(hostTypes()).not.toContain('Image');
    expect(hostTypes().length).toBeGreaterThan(0);
  });

  it('draws the milestone halo in on-band, the pair the contrast table holds at 3:1 or more', async () => {
    await render(<Component state="milestone" weeks={8} />);
    const flat = [screen.getByTestId('pact-halo').props.style].flat(Infinity).reduce((a, b) => ({ ...a, ...(b || {}) }), {});
    expect(flat.borderColor).toBe(themes.light['on-band']);
  });

  it('dims the band only when at risk', async () => {
    const dimmed = () =>
      [screen.getByTestId('pact-band').props.style]
        .flat(Infinity)
        .some((s) => s && typeof s.opacity === 'number' && s.opacity < 1);
    await render(<Component state="at_risk" weeks={2} hoursLeft={1} />);
    expect(screen.getByLabelText('I fare, 2 uger, 1 time tilbage')).toBeTruthy();
    expect(dimmed()).toBe(true);
    await render(<Component state="building" weeks={2} />);
    expect(dimmed()).toBe(false);
  });

  it('uses the singular and plural forms in da and en', async () => {
    await render(<Component state="building" weeks={1} />);
    expect(screen.getByLabelText('Båndet holder, 1 uge')).toBeTruthy();
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    expect(screen.getByLabelText('Band holding, 1 week')).toBeTruthy();
  });

  it("says Nobody's fault in English when lost", async () => {
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    await render(<Component state="lost" weeks={3} />);
    expect(screen.getByLabelText("Nobody's fault, 3 weeks")).toBeTruthy();
  });
});

// Dynamic type with wrapping (AC-8.7, wp8-a11y-pass-2): jest has no layout engine, so the wrap is held by the style.
describe('the words wrap at a large text size', () => {
  checkEachTest({ header: false });
  it('the chip row wraps and its words may shrink', async () => {
    await render(<StreakChip state="at_risk" weeks={3} hoursLeft={5} />);
    expect(StyleSheet.flatten(screen.getByTestId('streak-chip').props.style).flexWrap).toBe('wrap');
    for (const words of ['I fare', '5 timer tilbage']) {
      expect(StyleSheet.flatten(screen.getByText(words).props.style).flexShrink).toBe(1);
    }
  });

  it("the band's word row wraps and its words may shrink", async () => {
    await render(<PactBand state="building" weeks={3} />);
    const state = screen.getByText('Båndet holder');
    expect(StyleSheet.flatten(state.props.style).flexShrink).toBe(1);
    expect(StyleSheet.flatten(screen.getByTestId('pact-band-words').props.style).flexWrap).toBe('wrap');
  });
});

describe('the at-risk type', () => {
  checkEachTest({ header: false });
  it('requires the hours left', async () => {
    // @ts-expect-error at risk always says how many hours are left.
    const missing = <StreakChip state="at_risk" weeks={2} />;
    // @ts-expect-error only at risk takes hours.
    const extra = <StreakChip state="building" weeks={2} hoursLeft={3} />;
    expect([missing, extra]).toHaveLength(2);
  });
});

// Every streak_state has its visual (E8-7): the band box, its own mark or, for building, the glow ground, and
// the same words with Reduce Motion on and off (AC-8.9: no animation, same information).
const visualOf: Record<StreakState, { props: StreakProps; mark: (typeof marks)[number] | 'glow'; label: string }> = {
  building: { props: { state: 'building', weeks: 3 }, mark: 'glow', label: 'Båndet holder, 3 uger' },
  at_risk: { props: { state: 'at_risk', weeks: 3, hoursLeft: 5 }, mark: 'pact-ring', label: 'I fare, 3 uger, 5 timer tilbage' },
  rescued: { props: { state: 'rescued', weeks: 4 }, mark: 'pact-repair', label: 'Reddet, 4 uger' },
  lost: { props: { state: 'lost', weeks: 0 }, mark: 'pact-strike', label: 'Ingens skyld, 0 uger' },
  milestone: { props: { state: 'milestone', weeks: 8 }, mark: 'pact-halo', label: 'Milepæl, 8 uger' },
};

describe('every streak state has its visual', () => {
  checkEachTest({ header: false });
  it('lists each state of the domain once, and the table covers them all', () => {
    expect([...STREAK_STATES]).toEqual(['building', 'at_risk', 'rescued', 'lost', 'milestone']);
    expect(Object.keys(visualOf).sort()).toEqual([...STREAK_STATES].sort());
  });

  const groundOf = (testID: string) =>
    [screen.getByTestId(testID).props.style].flat(Infinity).reduce((a, b) => ({ ...a, ...(b || {}) }), {})
      .backgroundColor;

  describe.each([
    ['StreakChip', StreakChip, 'streak-chip'],
    ['PactBand', PactBand, 'pact-band-block'],
  ] as const)('%s', (_name, Component, rootID) => {
    describe.each([false, true])('with Reduce Motion %s', (reduced) => {
      it.each(STREAK_STATES)('draws %s with its visual and its words', async (state) => {
        jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockResolvedValue(reduced);
        const v = visualOf[state];
        await render(<Component {...v.props} />);
        await act(async () => {});
        expect(screen.getByTestId(`streak-visual-${state}`)).toBeTruthy();
        expect(screen.getByTestId('pact-band')).toBeTruthy();
        expect(screen.getByLabelText(v.label)).toBeTruthy();
        if (v.mark === 'glow') {
          for (const m of marks) expect(screen.queryByTestId(m)).toBeNull();
          expect(groundOf(rootID)).toBe(themes.light['band-glow']);
        } else {
          expect(screen.getByTestId(v.mark)).toBeTruthy();
        }
      });
    });
  });
});
