// The few named values the W1a shell uses, so components hold no raw colour or number.
// A stop-gap: the generated design tokens (packages/tokens, DESIGN-SYSTEM) replace this module.
export const theme = {
  color: {
    ink: '#2b2a28',
    inkSoft: '#5f5c57',
    ground: '#faf8f4',
    ok: '#2f6b3a',
    error: '#a3302a',
    onSolid: '#ffffff',
  },
  space: {
    s: 8,
    m: 16,
    l: 24,
  },
  font: {
    title: 28,
    body: 17,
    label: 15,
  },
  radius: 8,
} as const;
