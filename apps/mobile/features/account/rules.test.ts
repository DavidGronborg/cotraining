// The drift test for the data section's mirrored numbers: each constant in rules.ts equals its default in
// services/api/cotraining/settings.py, read as text with `\r\n` folded (the pattern of features/streak/rules.test.ts).
// And no leaf of the section's copy holds a digit, so a number reaches the screen only by interpolation.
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

function leaves(tree: object): string[] {
  return Object.values(tree).flatMap((v) => (typeof v === 'string' ? [v] : leaves(v as object)));
}

describe('the mirrored data-section numbers equal the settings.py defaults', () => {
  it.each([
    ['ERASURE_COMPLETION_DAYS', rules.ERASURE_COMPLETION_DAYS, 'erasure_completion_days'],
    ['EXPORT_TTL_HOURS', rules.EXPORT_TTL_HOURS, 'export_ttl_hours'],
  ] as const)('%s (%d) = settings.%s', (_name, value, setting) => {
    expect(value).toBe(intDefault(setting));
  });
});

describe('the data-section copy holds no number', () => {
  it.each([
    ['da', da.accountData],
    ['en', en.accountData],
  ] as const)('%s', (_lang, block) => {
    const all = leaves(block);
    expect(all.length).toBeGreaterThan(0);
    expect(all.filter((s) => /\d/.test(s))).toEqual([]);
  });
});
