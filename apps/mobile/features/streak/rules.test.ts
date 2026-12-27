// The drift test for the mirrored streak number: STREAK_RISK_HOURS in rules.ts equals the default in
// services/api/cotraining/settings.py, read as text with `\r\n` folded (the pattern of features/checkin/rules.test.ts).
// The rescue window's drift row is features/rescue/rules.test.ts's, beside the app's one mirror of it.
import { readFileSync } from 'fs';
import { join } from 'path';

import * as rules from './rules';

const SETTINGS = join(__dirname, '..', '..', '..', '..', 'services', 'api', 'cotraining', 'settings.py');
const text = readFileSync(SETTINGS, 'utf8').replace(/\r\n/g, '\n');

function intDefault(name: string): number {
  const m = new RegExp(String.raw`^\s+${name}: int = (\d+)`, 'm').exec(text);
  if (m === null) throw new Error(`settings.py has no int default for ${name}`);
  return Number(m[1]);
}

describe('the mirrored streak number equals the settings.py default', () => {
  it.each([
    ['STREAK_RISK_HOURS', rules.STREAK_RISK_HOURS, 'streak_risk_hours'],
  ] as const)('%s (%d) = settings.%s', (_name, value, setting) => {
    expect(value).toBe(intDefault(setting));
  });
});
