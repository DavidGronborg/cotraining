// The drift test for the mirrored rescue numbers: each constant in rules.ts equals the default in
// services/api/cotraining/settings.py, read as text with `\r\n` folded (the pattern of features/checkin/rules.test.ts).
// Also the digit rule and the banned words of UX-SPEC 11 for the rescue copy: a number in copy comes by interpolation.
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

describe('the mirrored rescue numbers equal the settings.py defaults', () => {
  it.each([
    ['RESCUES_PER_WEEK', rules.RESCUES_PER_WEEK, 'rescues_per_week'],
    ['RESCUE_WINDOW_HOURS', rules.RESCUE_WINDOW_HOURS, 'rescue_window_hours'],
  ] as const)('%s (%d) = settings.%s', (_name, value, setting) => {
    expect(value).toBe(intDefault(setting));
  });
});

describe('the rescue copy', () => {
  function strings(tree: unknown): string[] {
    if (typeof tree === 'string') return [tree];
    return tree !== null && typeof tree === 'object' ? Object.values(tree).flatMap(strings) : [];
  }
  const copy = [da, en].flatMap((c) => strings(c.rescue));

  it('is there to check', () => {
    expect(copy.length).toBeGreaterThan(0);
  });

  it('holds no digit outside its placeholders', () => {
    expect(copy.filter((s) => /\d/.test(s.replace(/\{\{[^}]*\}\}/g, '')))).toEqual([]);
  });

  it('uses none of the banned words of UX-SPEC 11', () => {
    const banned = /\b(submit|try again|something went wrong)\b|prøv igen|noget gik galt/i;
    expect(copy.filter((s) => banned.test(s))).toEqual([]);
  });
});
