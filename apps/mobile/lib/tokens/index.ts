// The design tokens the app consumes: the OKLCH source (source.ts) converted to sRGB at module load.
// No app import, so the module can move into a packages/tokens workspace unchanged once a second app needs it.
import { oklchToSrgb, toHex, toRgba } from './oklch';
import { colorSource, tokenNames, type ThemeName, type TokenName } from './source';

export type Theme = Readonly<Record<TokenName, string>>;

const clipped: { theme: ThemeName; token: TokenName }[] = [];

function derive(name: ThemeName): Theme {
  const out = {} as Record<TokenName, string>;
  for (const token of tokenNames) {
    const c = oklchToSrgb(colorSource[name][token]);
    if (c.clipped) clipped.push({ theme: name, token });
    out[token] = c.alpha < 1 ? toRgba(c) : toHex(c);
  }
  return Object.freeze(out);
}

/** Light and dark themes: `#rrggbb`, or `rgba()` for the shadow and pool tokens. */
export const themes: Readonly<Record<ThemeName, Theme>> = Object.freeze({
  light: derive('light'),
  dark: derive('dark'),
});

/** Tokens whose OKLCH value lies outside sRGB; their chroma was reduced at constant L and h. */
export const clippedTokens: readonly { theme: ThemeName; token: TokenName }[] = Object.freeze(clipped);

export { contrastRatio, relativeLuminance } from './contrast';
export { easing, edge, edgeSm, fonts, hairline, motion, radius, space, tokenNames, type } from './source';
export type { ThemeName, TokenName } from './source';
