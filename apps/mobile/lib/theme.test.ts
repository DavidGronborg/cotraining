import { theme } from './theme';
import { radius, space, themes, type } from './tokens';

describe('theme (the shell names, mapped from the light tokens)', () => {
  it('keeps the export shape the screens read', () => {
    expect(Object.keys(theme).sort()).toEqual(['color', 'font', 'radius', 'space']);
    expect(Object.keys(theme.color).sort()).toEqual(['error', 'ground', 'ink', 'inkSoft', 'ok', 'onSolid']);
    expect(Object.keys(theme.space).sort()).toEqual(['l', 'm', 's']);
    expect(Object.keys(theme.font).sort()).toEqual(['body', 'label', 'title']);
    expect(typeof theme.radius).toBe('number');
  });

  it('maps every colour to a light token', () => {
    expect(theme.color.ink).toBe(themes.light.ink);
    expect(theme.color.inkSoft).toBe(themes.light['ink-soft']);
    expect(theme.color.ground).toBe(themes.light['surface-page']);
    expect(theme.color.ok).toBe(themes.light['success-solid']);
    expect(theme.color.error).toBe(themes.light['danger-solid']);
    expect(theme.color.onSolid).toBe(themes.light['text-on-solid']);
  });

  it('maps the sizes to the scales', () => {
    expect(theme.space).toEqual({ s: space[2], m: space[4], l: space[5] });
    expect(theme.space).toEqual({ s: 8, m: 16, l: 24 });
    expect(theme.font).toEqual({ title: type.step4, body: type.step0, label: type.fsSmall });
    expect(theme.radius).toBe(radius.chip);
    expect(theme.radius).toBe(8);
  });
});
