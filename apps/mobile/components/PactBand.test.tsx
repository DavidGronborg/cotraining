import { act, render, screen } from '@testing-library/react-native';

import '../lib/i18n';
import { useLocaleStore } from '../lib/i18n/locale-store';
import { themes } from '../lib/tokens';
import { PactBand, StreakChip, type StreakProps } from './PactBand';

afterEach(async () => {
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

describe('the at-risk type', () => {
  it('requires the hours left', async () => {
    // @ts-expect-error at risk always says how many hours are left.
    const missing = <StreakChip state="at_risk" weeks={2} />;
    // @ts-expect-error only at risk takes hours.
    const extra = <StreakChip state="building" weeks={2} hoursLeft={3} />;
    expect([missing, extra]).toHaveLength(2);
  });
});
