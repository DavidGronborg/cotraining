// AC-8.7 / AC-8.9 "every animation has a reduced-motion version": motion starts only inside
// components/streak-motion.tsx, which waits for useReduceMotionSetting() to be known and false
// (components/streak-motion.test.tsx). This guard keeps it there: no other source file under components/ or the
// features this slice covers runs an Animated builder, makes an Animated.Value or uses LayoutAnimation, so new motion
// cannot bypass the hook unnoticed. Rendering an Animated.View with values from the hook (PactBand) is allowed.
// Not caught: a builder reached through a renamed import or a third-party animation library; review those by hand.
// Slice wp8-a11y-pass-1; features/today, plan, streak and recap joined the scan in pass 2 (wp8-a11y-pass-2).
import { readdirSync, readFileSync, statSync } from 'fs';
import { join, relative, sep } from 'path';

const ROOT = join(__dirname, '..');
const SCANNED = [
  'components',
  'features/auth',
  'features/pact',
  'features/profile',
  'features/settings',
  'features/checkin',
  'features/verify',
  'features/rescue',
  'features/today',
  'features/plan',
  'features/streak',
  'features/recap',
];
const MOTION_OWNER = 'components/streak-motion.tsx';
const SOURCE = /\.tsx?$/;
const TEST = /\.test\.tsx?$/;
/** An Animated builder call, a new animated value, or LayoutAnimation at all. */
const MOTION = /\bAnimated\s*\.\s*(?:timing|spring|decay|loop|sequence|parallel|stagger|delay)\s*\(|new\s+Animated\s*\.\s*(?:Value|ValueXY)\b|\bLayoutAnimation\b/;

function files(dir: string): string[] {
  return readdirSync(dir).flatMap((name) => {
    const full = join(dir, name);
    return statSync(full).isDirectory() ? files(full) : [full];
  });
}

function scanned(): string[] {
  return SCANNED.flatMap((d) => files(join(ROOT, d)))
    .map((f) => relative(ROOT, f).split(sep).join('/'))
    .filter((f) => SOURCE.test(f) && !TEST.test(f));
}

function moves(source: string): boolean {
  return MOTION.test(source.replace(/\r\n/g, '\n'));
}

describe('motion stays behind the reduced-motion hook', () => {
  it('scans the source it claims to', () => {
    const list = scanned();
    expect(list).toContain(MOTION_OWNER);
    expect(list).toContain('features/auth/ui.tsx');
    expect(list).toContain('features/rescue/RescueScreen.tsx');
    const pass2 = [
      'features/today/TodayScreen.tsx',
      'features/plan/PlanScreen.tsx',
      'features/streak/StreakScreen.tsx',
      'features/recap/RecapScreen.tsx',
    ];
    for (const f of pass2) expect(list).toContain(f);
  });

  it('the motion owner is the only file that starts motion', () => {
    const offenders = scanned().filter((f) => f !== MOTION_OWNER && moves(readFileSync(join(ROOT, f), 'utf8')));
    expect(offenders).toEqual([]);
  });

  it('recognises motion (negative control)', () => {
    expect(moves(readFileSync(join(ROOT, MOTION_OWNER), 'utf8'))).toBe(true);
    expect(moves('Animated.timing(v, { toValue: 1 }).start();')).toBe(true);
    expect(moves('const v = new Animated.Value(0);')).toBe(true);
    expect(moves("import { LayoutAnimation } from 'react-native';")).toBe(true);
    expect(moves('<Animated.View style={motion.band} />')).toBe(false);
  });
});
