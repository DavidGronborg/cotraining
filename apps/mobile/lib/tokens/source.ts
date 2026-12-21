// The design tokens, OKLCH source. Transcribed by hand from the AgentFabrikken platform record
// delivery/cotraining/prototypes/duo/tokens.base.css (the semantic layer, status, type, space, form,
// motion) and tokens.take.css (the Duo take layer), which DESIGN-SYSTEM section 2 names as the source of
// truth. Edit here only together with that CSS; sRGB is derived in index.ts, never written by hand.
//
// Each colour is [L %, C, h deg] or [L %, C, h deg, alpha]. var(--neutral-N) and var(--brand-N) are
// written as their resolved literal (hue 75). A CSS token with one value (no light-dark()) is written into
// both themes with the same value. Not transcribed: the primitive ramps (private, tokens.base.css:2), the
// derived action-hover/press/ghost and focus-halo (relative colour and color-mix), rim, pact-band* (aliases)
// and lock-* (the prototype's placeholder for the phone's system lock screen). See docs/DECISIONS.md, W2.

import type { Oklch } from './oklch';

export const tokenNames = [
  'surface-page',
  'surface-raised',
  'surface-sunken',
  'border-subtle',
  'border-strong',
  'text-primary',
  'text-secondary',
  'text-on-solid',
  'action-solid',
  'action-subtle',
  'focus-ring',
  'success-solid',
  'success-surface',
  'warning-solid',
  'warning-surface',
  'danger-solid',
  'danger-surface',
  'info-solid',
  'info-surface',
  'ink',
  'ink-soft',
  'stage',
  'stage-far',
  'shell',
  'board',
  'band',
  'band-edge',
  'band-glow',
  'on-band',
  'you',
  'you-edge',
  'you-soft',
  'on-you',
  'partner',
  'partner-soft',
  'key-face',
  'key-edge',
  'key-ring',
  'lens',
  'lens-2',
  'lens-ink',
  'wall',
  'floor',
  'rescue',
  'rescue-soft',
  'paper',
  'tag-paper',
  'tag-ink',
  'tag-line',
  'live',
  'live-soft',
  'on-live',
  'ground-shadow',
  'contact',
  'pool',
] as const;

export type TokenName = (typeof tokenNames)[number];
export type ThemeName = 'light' | 'dark';

const H = 75; // --hue-brand

export const colorSource: Readonly<Record<ThemeName, Readonly<Record<TokenName, Oklch>>>> = {
  light: {
    // tokens.base.css semantic layer
    'surface-page': [98.5, 0.0006, H], // --neutral-1
    'surface-raised': [100, 0, 0],
    'surface-sunken': [96, 0.0012, H], // --neutral-2
    'border-subtle': [87, 0.0038, H], // --neutral-4
    'border-strong': [48, 0.012, H], // --neutral-9
    'text-primary': [22, 0.0043, H], // --neutral-12
    'text-secondary': [42, 0.0109, H], // --neutral-10
    'text-on-solid': [99, 0.002, H],
    'action-solid': [48, 0.09, H], // --brand-9
    'action-subtle': [92, 0.018, H], // --brand-3
    'focus-ring': [56, 0.0846, H], // --brand-8
    // status (single-valued)
    'success-solid': [48, 0.1328, 150],
    'success-surface': [92, 0.05, 150],
    'warning-solid': [48, 0.1019, 75],
    'warning-surface': [92, 0.05, 75],
    'danger-solid': [48, 0.16, 25],
    'danger-surface': [92, 0.0409, 25],
    'info-solid': [48, 0.0961, 230],
    'info-surface': [92, 0.0483, 230],
    // tokens.take.css
    ink: [28, 0.02, 60],
    'ink-soft': [44, 0.014, 70],
    stage: [96.5, 0.009, 80],
    'stage-far': [92, 0.014, 80],
    shell: [94, 0.004, 75],
    board: [88, 0.016, 78],
    band: [86, 0.16, 95],
    'band-edge': [64, 0.14, 85],
    'band-glow': [95, 0.09, 95],
    'on-band': [24, 0.03, 75],
    you: [46, 0.1, 250],
    'you-edge': [36, 0.1, 255],
    'you-soft': [94, 0.03, 250],
    'on-you': [99, 0.002, 250],
    partner: [50, 0.13, 40],
    'partner-soft': [95, 0.03, 45],
    'key-face': [100, 0, 0],
    'key-edge': [80, 0.012, 75],
    'key-ring': [60, 0.014, 75],
    lens: [14, 0.012, 75],
    'lens-2': [22, 0.014, 75],
    'lens-ink': [96, 0.01, 80],
    wall: [82, 0.03, 245],
    floor: [70, 0.03, 70],
    rescue: [52, 0.12, 50],
    'rescue-soft': [95, 0.035, 70],
    paper: [98, 0.012, 90],
    'tag-paper': [96.5, 0.012, 90],
    'tag-ink': [26, 0.02, 70],
    'tag-line': [86, 0.03, 240],
    live: [52, 0.19, 27],
    'live-soft': [95, 0.03, 25],
    'on-live': [99, 0.004, 25],
    'ground-shadow': [70, 0.03, 70, 0.5],
    contact: [30, 0.03, 60, 0.55],
    pool: [99.5, 0.01, 90, 0.75],
  },
  dark: {
    'surface-page': [15, 0.012, H],
    'surface-raised': [19, 0.014, H],
    'surface-sunken': [12, 0.01, H],
    'border-subtle': [28, 0.012, H],
    'border-strong': [54, 0.016, H],
    'text-primary': [93, 0.006, H],
    'text-secondary': [72, 0.01, H],
    'text-on-solid': [16, 0.02, H],
    'action-solid': [72, 0.0576, H], // --brand-6
    'action-subtle': [26, 0.05, H],
    'focus-ring': [72, 0.0576, H], // --brand-6
    'success-solid': [48, 0.1328, 150],
    'success-surface': [92, 0.05, 150],
    'warning-solid': [48, 0.1019, 75],
    'warning-surface': [92, 0.05, 75],
    'danger-solid': [48, 0.16, 25],
    'danger-surface': [92, 0.0409, 25],
    'info-solid': [48, 0.0961, 230],
    'info-surface': [92, 0.0483, 230],
    ink: [93, 0.006, 75],
    'ink-soft': [76, 0.01, 75],
    stage: [22, 0.014, 75],
    'stage-far': [18.5, 0.013, 75],
    shell: [11, 0.008, 75],
    board: [26, 0.014, 75],
    band: [84, 0.15, 95],
    'band-edge': [58, 0.12, 85],
    'band-glow': [40, 0.09, 90],
    'on-band': [24, 0.03, 75],
    you: [72, 0.1, 250],
    'you-edge': [54, 0.1, 255],
    'you-soft': [27, 0.05, 250],
    'on-you': [17, 0.03, 250],
    partner: [77, 0.11, 40],
    'partner-soft': [28, 0.05, 40],
    'key-face': [26, 0.014, 75],
    'key-edge': [12, 0.01, 75],
    'key-ring': [52, 0.014, 75],
    lens: [14, 0.012, 75],
    'lens-2': [22, 0.014, 75],
    'lens-ink': [96, 0.01, 80],
    wall: [40, 0.04, 245],
    floor: [30, 0.03, 70],
    rescue: [78, 0.11, 55],
    'rescue-soft': [27, 0.045, 55],
    paper: [30, 0.016, 85],
    'tag-paper': [96.5, 0.012, 90],
    'tag-ink': [26, 0.02, 70],
    'tag-line': [86, 0.03, 240],
    live: [70, 0.18, 27],
    'live-soft': [28, 0.07, 27],
    'on-live': [16, 0.03, 27],
    'ground-shadow': [6, 0.01, 75, 0.75],
    contact: [3, 0.01, 75, 0.9],
    pool: [34, 0.02, 80, 0.5],
  },
};

const REM = 16;

/** --space-1..11 in pt. */
export const space = {
  1: 0.25 * REM,
  2: 0.5 * REM,
  3: 0.75 * REM,
  4: 1 * REM,
  5: 1.5 * REM,
  6: 2 * REM,
  7: 3 * REM,
  8: 4 * REM,
  9: 6 * REM,
  10: 8 * REM,
  11: 10 * REM,
} as const;

/** --radius, --radius-sm, --r-key, --r-panel, --r-chip, --r-frame in pt. */
export const radius = {
  base: 6,
  sm: 3,
  key: 0.875 * REM,
  panel: 0.375 * REM,
  chip: 0.5 * REM,
  frame: 2.75 * REM,
} as const;

/** --edge, --edge-sm (the raised key's bottom edge) and --border-hairline in pt. */
export const edge = 0.3125 * REM;
export const edgeSm = 0.1875 * REM;
export const hairline = 1;

/**
 * The --step-* ramp at its clamp minimum (React Native has no vw; dynamic type scales it), with --step-0
 * from the take layer, plus --fs-label and --fs-small. In pt.
 */
export const type = {
  stepMinus2: 0.75 * REM,
  stepMinus1: 0.809 * REM,
  step0: 1 * REM,
  step1: 1.101 * REM,
  step2: 1.252 * REM,
  step3: 1.428 * REM,
  step4: 1.633 * REM,
  step5: 1.871 * REM,
  step6: 2.148 * REM,
  fsLabel: 0.8125 * REM,
  fsSmall: 0.9375 * REM,
} as const;

/** Family names only; nothing is loaded here (the ttf bundling is a later slice). */
export const fonts = {
  display: 'Bricolage Grotesque',
  body: 'Hanken Grotesk',
} as const;

/** Durations in ms. The reduced-motion branch (1 ms) is the consumer's. */
export const motion = {
  micro: 125,
  base: 250,
  slow: 450,
  press: 70,
  release: 340,
} as const;

/** cubic-bezier control points; spring and spring-soft are the CSS fallbacks of their linear() curves. */
export const easing = {
  easeOut: [0.2, 0, 0, 1],
  easeSpring: [0.16, 1, 0.3, 1],
  spring: [0.34, 1.56, 0.64, 1],
  springSoft: [0.22, 1.28, 0.42, 1],
} as const;
