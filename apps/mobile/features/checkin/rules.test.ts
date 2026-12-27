// The drift test for the mirrored check-in numbers: each constant in rules.ts equals the default in
// services/api/cotraining/settings.py, read as text with `\r\n` folded (the pattern of features/pact/rules.test.ts).
// Also the digit rule for the check-in and verify copy: a number in copy comes by interpolation (UX-SPEC 11).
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

describe('the mirrored check-in numbers equal the settings.py defaults', () => {
  it.each([
    ['VERIFY_TIMEOUT_HOURS', rules.VERIFY_TIMEOUT_HOURS, 'verify_timeout_hours'],
    ['SESSION_MIN_MINUTES', rules.SESSION_MIN_MINUTES, 'session_min_minutes'],
    ['SESSION_MAX_HOURS', rules.SESSION_MAX_HOURS, 'session_max_hours'],
    ['DISPUTE_REASON_MAX_CHARS', rules.DISPUTE_REASON_MAX_CHARS, 'dispute_reason_max_chars'],
    ['REPROOF_LIMIT', rules.REPROOF_LIMIT, 'reproof_limit'],
  ] as const)('%s (%d) = settings.%s', (_name, value, setting) => {
    expect(value).toBe(intDefault(setting));
  });
});

describe('the check-in and verify copy takes its numbers by interpolation', () => {
  function strings(tree: unknown): string[] {
    if (typeof tree === 'string') return [tree];
    return tree !== null && typeof tree === 'object' ? Object.values(tree).flatMap(strings) : [];
  }

  it('holds no digit outside its placeholders', () => {
    const withDigits = [da, en]
      .flatMap((c) => strings({ checkin: c.checkin, verify: c.verify }))
      .filter((s) => /\d/.test(s.replace(/\{\{[^}]*\}\}/g, '')));
    expect(withDigits).toEqual([]);
  });

  it('uses none of the banned words of UX-SPEC 11', () => {
    const banned = /\b(submit|try again|something went wrong)\b|prøv igen|noget gik galt/i;
    const hits = [da, en].flatMap((c) => strings({ checkin: c.checkin, verify: c.verify })).filter((s) => banned.test(s));
    expect(hits).toEqual([]);
  });
});
