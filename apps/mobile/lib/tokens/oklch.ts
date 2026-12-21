// OKLCH to sRGB, because React Native does not reliably take oklch() (DESIGN-SYSTEM section 2).
// OKLab matrices: Björn Ottosson, https://bottosson.github.io/posts/oklab/. Checked in oklch.test.ts
// against the hex comments of the platform's prototypes/duo/tokens.base.css. No dependency.

/** CSS oklch(): lightness in percent, chroma, hue in degrees, optional alpha (0 to 1). */
export type Oklch = readonly [lPercent: number, c: number, hDeg: number, alpha?: number];

/** sRGB channels in [0, 1], gamma-encoded. `clipped` is true when the input lay outside sRGB. */
export type Srgb = { r: number; g: number; b: number; alpha: number; clipped: boolean };

const EPS = 1e-6;

function oklabToLinearSrgb(l: number, a: number, b: number): [number, number, number] {
  const l_ = l + 0.3963377774 * a + 0.2158037573 * b;
  const m_ = l - 0.1055613458 * a - 0.0638541728 * b;
  const s_ = l - 0.0894841775 * a - 1.291485548 * b;
  const L = l_ * l_ * l_;
  const M = m_ * m_ * m_;
  const S = s_ * s_ * s_;
  return [
    4.0767416621 * L - 3.3077115913 * M + 0.2309699292 * S,
    -1.2684380046 * L + 2.6097574011 * M - 0.3413193965 * S,
    -0.0041960863 * L - 0.7034186147 * M + 1.707614701 * S,
  ];
}

function linearAt(lPercent: number, c: number, hDeg: number): [number, number, number] {
  const h = (hDeg * Math.PI) / 180;
  return oklabToLinearSrgb(lPercent / 100, c * Math.cos(h), c * Math.sin(h));
}

function inGamut(rgb: readonly number[]): boolean {
  return rgb.every((x) => x >= -EPS && x <= 1 + EPS);
}

function encode(x: number): number {
  const v = x <= 0.0031308 ? 12.92 * x : 1.055 * Math.pow(x, 1 / 2.4) - 0.055;
  return Math.min(1, Math.max(0, v));
}

/**
 * Converts one OKLCH colour to sRGB. Out of gamut, chroma is reduced at constant lightness and hue
 * (24 bisection steps) to the largest in-gamut value, and `clipped` is set.
 */
export function oklchToSrgb(v: Oklch): Srgb {
  const [l, c, h, alpha = 1] = v;
  let rgb = linearAt(l, c, h);
  let clipped = false;
  if (!inGamut(rgb)) {
    clipped = true;
    let lo = 0;
    let hi = c;
    for (let i = 0; i < 24; i += 1) {
      const mid = (lo + hi) / 2;
      if (inGamut(linearAt(l, mid, h))) lo = mid;
      else hi = mid;
    }
    rgb = linearAt(l, lo, h);
  }
  return { r: encode(rgb[0]), g: encode(rgb[1]), b: encode(rgb[2]), alpha, clipped };
}

function byte(x: number): number {
  return Math.round(Math.min(1, Math.max(0, x)) * 255);
}

/** `#rrggbb`, lower case; alpha is ignored. */
export function toHex(c: Srgb): string {
  return `#${[c.r, c.g, c.b].map((x) => byte(x).toString(16).padStart(2, '0')).join('')}`;
}

/** `rgba(r, g, b, a)` with 0 to 255 channels. */
export function toRgba(c: Srgb): string {
  return `rgba(${byte(c.r)}, ${byte(c.g)}, ${byte(c.b)}, ${c.alpha})`;
}
