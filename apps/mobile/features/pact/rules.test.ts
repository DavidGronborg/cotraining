// The drift test for the mirrored pact numbers: each constant in rules.ts equals the default in
// services/api/cotraining/settings.py, read as text (the pattern of modal-guard.test.ts).
import { readFileSync } from 'fs';
import { join } from 'path';

import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import * as rules from './rules';

const SETTINGS = join(__dirname, '..', '..', '..', '..', 'services', 'api', 'cotraining', 'settings.py');
const text = readFileSync(SETTINGS, 'utf8').replace(/\r\n/g, '\n');

function intDefault(name: string): number {
  const m = new RegExp(String.raw`^\s+${name}: int = (\d+)`, 'm').exec(text);
  if (m === null) throw new Error(`settings.py has no int default for ${name}`);
  return Number(m[1]);
}

function rangeDefault(name: string): { min: number; max: number } {
  const pattern = String.raw`^\s+${name}: IntRange = field\(\s*default_factory=lambda: IntRange\(min=(\d+), max=(\d+)\)`;
  const m = new RegExp(pattern, 'm').exec(text);
  if (m === null) throw new Error(`settings.py has no IntRange default for ${name}`);
  return { min: Number(m[1]), max: Number(m[2]) };
}

describe('the mirrored pact numbers equal the settings.py defaults', () => {
  it.each([
    ['SNAPS_PER_SESSION_MIN', rules.SNAPS_PER_SESSION_MIN, 'snaps_per_session_min'],
    ['SNAPS_PER_SESSION_MAX', rules.SNAPS_PER_SESSION_MAX, 'snaps_per_session_max'],
    ['MEDIA_RETENTION_DAYS', rules.MEDIA_RETENTION_DAYS, 'media_retention_days'],
    ['DEFAULT_LENGTH_WEEKS', rules.DEFAULT_LENGTH_WEEKS, 'pact_length_weeks_default'],
    ['RELIABILITY_SCALE', rules.RELIABILITY_SCALE, 'reliability_scale'],
    ['RESCHEDULES_PER_USER_PER_WEEK', rules.RESCHEDULES_PER_USER_PER_WEEK, 'reschedules_per_user_per_week'],
  ] as const)('%s (%d) = settings.%s', (_name, value, setting) => {
    expect(value).toBe(intDefault(setting));
  });

  it('the weekly target range is settings.weekly_target_range', () => {
    expect({ min: rules.WEEKLY_TARGET_MIN, max: rules.WEEKLY_TARGET_MAX }).toEqual(rangeDefault('weekly_target_range'));
  });

  it('offers exactly the targets in the range', () => {
    const { min, max } = rangeDefault('weekly_target_range');
    expect(rules.weeklyTargets()).toEqual(Array.from({ length: max - min + 1 }, (_, i) => min + i));
  });

  it('names a consent text version', () => {
    expect(rules.CONSENT_TEXT_VERSION).toMatch(/^w\d+-\d+$/);
  });
});

describe('the W5 copy takes its numbers from rules.ts (UX-SPEC 11)', () => {
  const catalogues = [da, en];

  function strings(tree: unknown): string[] {
    if (typeof tree === 'string') return [tree];
    return tree !== null && typeof tree === 'object' ? Object.values(tree).flatMap(strings) : [];
  }

  it('holds no digit in the invite, pact terms, Today, pact profile and settings groups', () => {
    const withDigits = catalogues
      .flatMap((c) =>
        strings({ invite: c.invite, pactTerms: c.pactTerms, today: c.today, pactProfile: c.pactProfile, settings: c.settings }),
      )
      .filter((s) => /\d/.test(s));
    expect(withDigits).toEqual([]);
  });

  it('holds no digit in the plan week copy outside its placeholders (W7)', () => {
    const withDigits = catalogues
      .flatMap((c) => strings({ plan: c.plan, todayPlan: c.today.plan }))
      .filter((s) => /\d/.test(s.replace(/\{\{[^}]*\}\}/g, '')));
    expect(withDigits).toEqual([]);
  });
});
