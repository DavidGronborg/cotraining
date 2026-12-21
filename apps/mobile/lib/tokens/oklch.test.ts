import { contrastRatio, relativeLuminance } from './contrast';
import { oklchToSrgb, toHex, toRgba } from './oklch';

// The hex comments beside the ramps in the platform's prototypes/duo/tokens.base.css are the reference:
// the browser computed them from the same OKLCH values.
const reference: [name: string, l: number, c: number, h: number, hex: string][] = [
  ['neutral-1', 98.5, 0.0006, 75, '#FAFAFA'],
  ['neutral-12', 22, 0.0043, 75, '#1C1A18'],
  ['brand-1', 98.5, 0.0045, 75, '#FCFAF7'],
  ['brand-9', 48, 0.09, 75, '#7B5518'],
  ['brand-12', 22, 0.0324, 75, '#241808'],
];

function channels(hex: string): number[] {
  return [1, 3, 5].map((i) => parseInt(hex.slice(i, i + 2), 16));
}

describe('oklchToSrgb', () => {
  it.each(reference)('%s reproduces its CSS hex comment within 1/255 per channel', (_name, l, c, h, hex) => {
    const got = channels(toHex(oklchToSrgb([l, c, h])));
    const want = channels(hex);
    got.forEach((v, i) => expect(Math.abs(v - want[i])).toBeLessThanOrEqual(1));
  });

  it('maps L 100% to white and L 0% to black', () => {
    expect(toHex(oklchToSrgb([100, 0, 0]))).toBe('#ffffff');
    expect(toHex(oklchToSrgb([0, 0, 0]))).toBe('#000000');
  });

  it('clips an out-of-gamut colour into [0, 1] and says so', () => {
    // A saturated green far outside sRGB (light band, oklch(86% 0.16 95), turned out to be inside).
    const green = oklchToSrgb([90, 0.3, 140]);
    expect(green.clipped).toBe(true);
    for (const v of [green.r, green.g, green.b]) {
      expect(v).toBeGreaterThanOrEqual(0);
      expect(v).toBeLessThanOrEqual(1);
    }
  });

  it('leaves an in-gamut colour unclipped', () => {
    expect(oklchToSrgb([48, 0.09, 75]).clipped).toBe(false);
  });

  it('keeps the alpha channel', () => {
    expect(oklchToSrgb([70, 0.03, 70, 0.5]).alpha).toBe(0.5);
    expect(oklchToSrgb([70, 0.03, 70]).alpha).toBe(1);
  });
});

describe('toHex and toRgba', () => {
  it('writes lower-case #rrggbb', () => {
    expect(toHex({ r: 1, g: 0.5, b: 0, alpha: 1, clipped: false })).toBe('#ff8000');
  });

  it('writes rgba() with the alpha', () => {
    expect(toRgba({ r: 1, g: 0, b: 0, alpha: 0.5, clipped: false })).toBe('rgba(255, 0, 0, 0.5)');
  });
});

describe('contrastRatio (WCAG 2.x)', () => {
  it('is 21 for black on white', () => {
    expect(contrastRatio('#000000', '#ffffff')).toBeCloseTo(21, 3);
  });

  it('is 1 for equal colours', () => {
    expect(contrastRatio('#7b5518', '#7b5518')).toBe(1);
  });

  it('is symmetric', () => {
    expect(contrastRatio('#1c1a18', '#fafafa')).toBe(contrastRatio('#fafafa', '#1c1a18'));
  });

  it('gives white a luminance of 1 and black 0', () => {
    expect(relativeLuminance('#ffffff')).toBeCloseTo(1, 6);
    expect(relativeLuminance('#000000')).toBe(0);
  });
});
