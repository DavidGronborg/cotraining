import { edge, edgeSm, hairline, motion, radius, space, themes, type } from './index';

describe('scales (1 rem = 16 pt)', () => {
  it('space is space-1..11', () => {
    expect(space).toEqual({ 1: 4, 2: 8, 3: 12, 4: 16, 5: 24, 6: 32, 7: 48, 8: 64, 9: 96, 10: 128, 11: 160 });
  });

  it('radius holds the base and the take radii', () => {
    expect(radius).toEqual({ base: 6, sm: 3, key: 14, panel: 6, chip: 8, frame: 44 });
  });

  it('type takes step-0 from the take layer and the clamp minimum elsewhere', () => {
    expect(type.step0).toBe(16);
    expect(type.stepMinus2).toBe(12);
    expect(type.fsLabel).toBe(13);
    expect(type.fsSmall).toBe(15);
  });

  it('motion is in milliseconds', () => {
    expect(motion).toEqual({ micro: 125, base: 250, slow: 450, press: 70, release: 340 });
  });

  it('edges and the hairline', () => {
    expect(edge).toBe(5);
    expect(edgeSm).toBe(3);
    expect(hairline).toBe(1);
  });
});

describe('themes', () => {
  it('light and dark carry the same tokens', () => {
    expect(Object.keys(themes.light).sort()).toEqual(Object.keys(themes.dark).sort());
  });

  it('every value is #rrggbb or rgba()', () => {
    for (const t of [themes.light, themes.dark]) {
      for (const v of Object.values(t)) expect(v).toMatch(/^#[0-9a-f]{6}$|^rgba\(/);
    }
  });

  it('the camera surface is dark in both themes', () => {
    expect(themes.light.lens).toBe(themes.dark.lens);
  });
});
