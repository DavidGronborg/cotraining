// The planned lengths the pre-start screen offers lie inside the server's bounds (session_min_minutes to
// session_max_hours, mirrored in features/checkin/rules.ts, whose own test reads settings.py), and the default is one.
import { SESSION_MAX_HOURS, SESSION_MIN_MINUTES } from '../checkin/rules';
import { PLANNED_MINUTES_DEFAULT, PLANNED_MINUTES_OPTIONS } from './rules';

const MINUTES_PER_HOUR = 60;

describe('the planned lengths (W15a decision 13)', () => {
  it('each lies inside the server bounds, shortest first, with no repeat', () => {
    expect(PLANNED_MINUTES_OPTIONS.length).toBeGreaterThan(0);
    for (const m of PLANNED_MINUTES_OPTIONS) {
      expect(Number.isInteger(m)).toBe(true);
      expect(m).toBeGreaterThanOrEqual(SESSION_MIN_MINUTES);
      expect(m).toBeLessThanOrEqual(SESSION_MAX_HOURS * MINUTES_PER_HOUR);
    }
    expect([...PLANNED_MINUTES_OPTIONS].sort((a, b) => a - b)).toEqual(PLANNED_MINUTES_OPTIONS);
    expect(new Set(PLANNED_MINUTES_OPTIONS).size).toBe(PLANNED_MINUTES_OPTIONS.length);
  });

  it('the default is one of the options', () => {
    expect(PLANNED_MINUTES_OPTIONS).toContain(PLANNED_MINUTES_DEFAULT);
  });
});
