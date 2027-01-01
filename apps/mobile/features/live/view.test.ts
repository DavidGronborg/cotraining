// Screen 15's state from the current week: live only for the partner's live session, otherwise idle with the
// partner's next planned or due session that has not started. My own sessions never count.
import { memberPlan, session, USER_A, USER_B, week } from '../../lib/testing/fixtures';
import { partnerView } from './view';

const NOW = Date.parse('2027-03-23T12:00:00Z');

function weekWith(mine: Parameters<typeof session>[0][], theirs: Parameters<typeof session>[0][], rescues: Parameters<typeof session>[0][] = []) {
  return week({
    status: 'locked',
    plans: [
      memberPlan({ user_id: USER_A, sessions: mine.map((s, i) => session({ id: `a-${i}`, user_id: USER_A, ...s })) }),
      memberPlan({ user_id: USER_B, sessions: theirs.map((s, i) => session({ id: `b-${i}`, user_id: USER_B, ...s })) }),
    ],
    rescues: rescues.map((s, i) => session({ id: `r-${i}`, ...s })),
  });
}

describe('partnerView', () => {
  it("is live for the partner's live session", () => {
    const view = partnerView(weekWith([], [{ status: 'verified' }, { status: 'live', started_at: '2027-03-23T11:40:00Z' }]), USER_B, NOW);
    expect(view.kind).toBe('live');
    expect(view.kind === 'live' && view.session.id).toBe('b-1');
  });

  it('is idle with the earliest future planned session when none is live', () => {
    const view = partnerView(
      weekWith(
        [],
        [
          { status: 'planned', slot_start_at: '2027-03-25T07:00:00Z' },
          { status: 'planned', slot_start_at: '2027-03-23T07:00:00Z' },
          { status: 'planned', slot_start_at: '2027-03-24T17:00:00Z' },
        ],
      ),
      USER_B,
      NOW,
    );
    expect(view).toEqual({ kind: 'idle', next: expect.objectContaining({ slot_start_at: '2027-03-24T17:00:00Z' }) });
  });

  it("counts the partner's due rescue row as a next slot", () => {
    const view = partnerView(weekWith([], [], [{ user_id: USER_B, status: 'due', slot_start_at: '2027-03-23T18:00:00Z' }]), USER_B, NOW);
    expect(view).toEqual({ kind: 'idle', next: expect.objectContaining({ id: 'r-0' }) });
  });

  it('is idle with no next slot when the partner has nothing ahead', () => {
    expect(partnerView(weekWith([], [{ status: 'submitted' }, { status: 'missed' }]), USER_B, NOW)).toEqual({ kind: 'idle', next: undefined });
    expect(partnerView(weekWith([], []), USER_B, NOW)).toEqual({ kind: 'idle', next: undefined });
  });

  it('ignores my own live session and my own rescue rows', () => {
    const view = partnerView(
      weekWith([{ status: 'live' }], [], [{ user_id: USER_A, status: 'live' }, { user_id: USER_A, status: 'due', slot_start_at: '2027-03-24T07:00:00Z' }]),
      USER_B,
      NOW,
    );
    expect(view).toEqual({ kind: 'idle', next: undefined });
  });

  it.each(['submitted', 'verified', 'disputed', 'rescued'])('a %s session is not live', (status) => {
    expect(partnerView(weekWith([], [{ status, started_at: '2027-03-23T11:00:00Z' }]), USER_B, NOW).kind).toBe('idle');
  });

  it('is idle without a week or a partner', () => {
    expect(partnerView(undefined, USER_B, NOW)).toEqual({ kind: 'idle', next: undefined });
    expect(partnerView(weekWith([], [{ status: 'live' }]), undefined, NOW)).toEqual({ kind: 'idle', next: undefined });
  });
});
