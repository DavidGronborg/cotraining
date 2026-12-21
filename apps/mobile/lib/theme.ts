// The few named values the shell's screens read, so components hold no raw colour or number.
// Mapped from the design tokens in lib/tokens (OKLCH source converted to sRGB). It exports the light theme
// until a useTheme() slice switches light and dark; new code may read lib/tokens directly.
import { radius, space, themes, type } from './tokens';

const light = themes.light;

export const theme = {
  color: {
    ink: light.ink,
    inkSoft: light['ink-soft'],
    ground: light['surface-page'],
    ok: light['success-solid'],
    error: light['danger-solid'],
    onSolid: light['text-on-solid'],
  },
  space: {
    s: space[2],
    m: space[4],
    l: space[5],
  },
  font: {
    title: type.step4,
    body: type.step0,
    label: type.fsSmall,
  },
  radius: radius.chip,
} as const;
