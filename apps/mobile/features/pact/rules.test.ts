// The drift test for the mirrored pact numbers: each constant in rules.ts equals the default in
// services/api/cotraining/settings.py, read as text (the pattern of modal-guard.test.ts). Also the consent text
// versions (W15a): each version's text fingerprint is recorded here, so a consent copy change without a version bump
// fails.
import { createHash } from 'crypto';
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

// The server's ConsentVersion pattern, read from services/api/cotraining/http/fields.py as text like settings.py above,
// so a server change is seen here (round-1 review, F-m6): a version the app sends must pass it.
const FIELDS = join(__dirname, '..', '..', '..', '..', 'services', 'api', 'cotraining', 'http', 'fields.py');
const fieldsText = readFileSync(FIELDS, 'utf8').replace(/\r\n/g, '\n');

function serverVersionPattern(): RegExp {
  const m = /^ConsentVersion = Annotated\[str, Field\(pattern=r"([^"]+)"\)\]$/m.exec(fieldsText);
  if (m === null) throw new Error('fields.py has no ConsentVersion pattern');
  return new RegExp(m[1]);
}
const SERVER_VERSION = serverVersionPattern();

/** The fingerprint of a consent text in both catalogues: what a version stands for. */
function fingerprint(text: unknown): string {
  return createHash('sha256').update(JSON.stringify(text)).digest('hex');
}

// One entry per version ever sent, never edited: a new consent text gets a new version and a new line here (W15a
// decision 6). A wording change from David or counsel (C1, C4) bumps the version in rules.ts and adds its line.
const RECEIVE_CONSENT: Record<string, string> = {
  'w5-1': '0ddfd7aaf5bb3a4b4d3f1c37ebf70c9fe878c868f564ea2af165bde196c3b6df',
};
// The session fingerprint also covers every value the sheet interpolates (`days`, ConsentSheet.tsx:56), so a retention
// change bumps the version. s1-1 was re-recorded in integration round 1 with `days` added: no build carrying it shipped.
const SESSION_CONSENT: Record<string, string> = {
  's1-1': '9ec91ae8caf8ae3a24e53ff908b1ce5060bed96fc0ef1b9b4821c6f91777c12d',
};

describe('the consent text versions (W15a, AC-2.3, AC-9.5, THREAT-MODEL T8)', () => {
  it('reads the server pattern from fields.py, and it refuses what the server refuses', () => {
    expect(SERVER_VERSION.source).toBe('^[a-z0-9][a-z0-9.-]{0,31}$');
    expect('-s1').not.toMatch(SERVER_VERSION);
    expect('a'.repeat(33)).not.toMatch(SERVER_VERSION);
  });

  it('both pass the server pattern', () => {
    expect(rules.CONSENT_TEXT_VERSION).toMatch(SERVER_VERSION);
    expect(rules.SESSION_CONSENT_TEXT_VERSION).toMatch(SERVER_VERSION);
  });

  it('the receive-consent text is the one its version was recorded for', () => {
    expect(fingerprint([da.pactTerms.consent, en.pactTerms.consent])).toBe(RECEIVE_CONSENT[rules.CONSENT_TEXT_VERSION]);
  });

  it('the per-session consent sheet is the one its version was recorded for', () => {
    expect(fingerprint([da.session.consent, en.session.consent, { days: rules.MEDIA_RETENTION_DAYS }])).toBe(SESSION_CONSENT[rules.SESSION_CONSENT_TEXT_VERSION]);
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
