// Screen 17's snap area view-model (slice wp8-verify-screen-static): the manual path's empty state with the pact's
// snap range read from features/pact/rules.ts, counted snaps that cannot be shown yet, synthetic slots passed through,
// the closed set of snap-level missed reasons, and the snap copy free of UX-SPEC 11's user-copy words.
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { session, snapSlot } from '../../lib/testing/fixtures';
import { SNAPS_PER_SESSION_MAX, SNAPS_PER_SESSION_MIN } from '../pact/rules';
import { SNAP_MISSED_REASONS, snapAreaOf, snapMissedReasonKey } from './snaps';

describe('snapAreaOf', () => {
  it('reads a session with no snap as the empty state, with the pact’s snap range', () => {
    expect(snapAreaOf(session({ check_in_mode: 'manual' }))).toEqual({
      kind: 'empty',
      count: 0,
      min: SNAPS_PER_SESSION_MIN,
      max: SNAPS_PER_SESSION_MAX,
    });
  });

  it('reads an empty slot list as no slots at all', () => {
    expect(snapAreaOf(session(), []).kind).toBe('empty');
  });

  it('gives a counted snap with no read one slot each that cannot be shown', () => {
    expect(snapAreaOf(session({ snap_count: 2 }))).toEqual({
      kind: 'slots',
      slots: [{ kind: 'unavailable' }, { kind: 'unavailable' }],
      missed: 0,
    });
  });

  it('passes synthetic slots through and counts the missed ones', () => {
    const slots = [
      ...SNAP_MISSED_REASONS.map((reason) => snapSlot({ reason })),
      snapSlot({ kind: 'unavailable' }),
    ];
    const area = snapAreaOf(session({ snap_count: 1 }), slots);
    expect(area).toEqual({ kind: 'slots', slots, missed: SNAP_MISSED_REASONS.length });
  });
});

describe('snapMissedReasonKey', () => {
  it.each(SNAP_MISSED_REASONS)('maps %s to its own key', (reason) => {
    expect(snapMissedReasonKey(reason)).toBe(`verify.snaps.reason.${reason}`);
  });

  it.each([null, 'bogus', 'below_minimum'])('maps %j to other', (reason) => {
    expect(snapMissedReasonKey(reason)).toBe('verify.snaps.reason.other');
  });

  it('has copy for every reason in both catalogues', () => {
    for (const c of [da, en]) {
      for (const reason of [...SNAP_MISSED_REASONS, 'other'] as const) {
        expect(c.verify.snaps.reason[reason].length).toBeGreaterThan(0);
      }
    }
  });
});

describe('the snap copy', () => {
  function strings(tree: unknown): string[] {
    if (typeof tree === 'string') return [tree];
    return tree !== null && typeof tree === 'object' ? Object.values(tree).flatMap(strings) : [];
  }

  it('never says capture, media or content (UX-SPEC 11)', () => {
    const words = /\b(capture|media|content)\b|optag|medie|indhold/i;
    const all = [da, en].flatMap((c) => strings(c.verify.snaps));
    expect(all.length).toBeGreaterThan(0);
    expect(all.filter((s) => words.test(s))).toEqual([]);
  });
});
