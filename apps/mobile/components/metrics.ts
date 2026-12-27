// Named sizes the shared components use that are not on the lib/tokens `space` scale, each with its source.
// A component holds no raw size (apps/mobile/AGENTS.md Conventions): it reads these or lib/tokens.
import { space } from '../lib/tokens';

/** UX-SPEC 12 accessibility floor: every target is at least 44 by 44 pt. */
export const MIN_TARGET = 44;

/** DESIGN-SYSTEM 3: face crops at 32 to 56 pt; 32 and 48 pt from the `space` scale. */
export const AVATAR = { sm: space[6], md: space[7] } as const;

/** The camera-live pill's minimum height; ScreenHeader reserves it (with PILL_OFFSET) so the pill keeps the top-left spot (UX-SPEC 4, 7). */
export const PILL_RESERVE = MIN_TARGET;

/** The pill's gap below the status bar. */
export const PILL_OFFSET = space[1];

/** Where the pill ends below the status bar; ScreenHeader starts its content row here, so the two never overlap. */
export const PILL_CLEARANCE = PILL_OFFSET + PILL_RESERVE;

/** The pill paints above every other element of the root tree (AC-4.11: never covered). */
export const Z_PILL = 1000;

/** The at-risk band is dimmed (UX-SPEC 10); the opacity of the dimmed band. */
export const DIMMED = 0.45;

/** A full circle for any square side (half the side or more). */
export const ROUND = 999;

/** The at-risk ring's peak scale while it pulses (UX-SPEC 10: at risk "runs a ring"); its rest scale is 1. */
export const PULSE_SCALE = 1.08;

/** The milestone halo's scale before it springs in once (DESIGN-SYSTEM streak states: milestone halo). */
export const HALO_START_SCALE = 0.6;

/** The band's opacity at the start of a state change; it fades to 1 (UX-SPEC 12 motion). */
export const ENTER_OPACITY = 0;
