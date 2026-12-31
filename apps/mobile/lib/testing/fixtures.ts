// Test helpers only: no app module imports this file. Every value is synthetic.
//
// Opaque credential values are built by `opaque()`, never assigned as a literal, so the secret scan's
// `generic-assignment` rule (scripts/secret-scan.mjs) never sees a credential-shaped assignment.
import type { components } from '@cotraining/contracts';

export const BASE = 'http://api.synthetic.test';

/** A synthetic opaque value: `synthetic-<tag>`. */
export function opaque(tag: string): string {
  return ['synthetic', tag].join('-');
}

/** A minimal fetch Response. */
export function response(status: number, body?: unknown): Response {
  const text = body === undefined ? '' : typeof body === 'string' ? body : JSON.stringify(body);
  return {
    ok: status >= 200 && status < 300,
    status,
    text: () => Promise.resolve(text),
  } as unknown as Response;
}

export function pair(tag: string, expiresIn = 900): components['schemas']['TokenPairResponse'] {
  return {
    access_token: opaque(`access-${tag}`),
    refresh_token: opaque(`refresh-${tag}`),
    expires_in: expiresIn,
    token_type: 'bearer',
  };
}

export function me(overrides: Partial<components['schemas']['MeResponse']> = {}): components['schemas']['MeResponse'] {
  return {
    id: '00000000-0000-7000-8000-000000000001',
    email: 'tester-a@example.test',
    display_name: 'user-synthetic-a',
    locale: 'da',
    timezone: 'Europe/Copenhagen',
    devices: [],
    ...overrides,
  };
}

/** Synthetic user ids, UUID-shaped like `me()`'s: A is the signed-in user, B the partner. */
export const USER_A = '00000000-0000-7000-8000-000000000001';
export const USER_B = '00000000-0000-7000-8000-000000000002';

type Member = components['schemas']['MemberResponse'];

export function member(overrides: Partial<Member> = {}): Member {
  return {
    user_id: USER_A,
    display_name: 'user-synthetic-a',
    joined_at: '2026-12-01T10:00:00Z',
    left_at: null,
    signed_at: null,
    weekly_target: null,
    ...overrides,
  };
}

/** A synthetic pact (`pact-demo-1`): pending, created by user A, with A alone unless members are given. */
export function pact(overrides: Partial<components['schemas']['PactResponse']> = {}): components['schemas']['PactResponse'] {
  return {
    id: '00000000-0000-7000-8000-0000000000a1',
    status: 'pending',
    created_at: '2026-12-01T10:00:00Z',
    created_by: USER_A,
    activated_at: null,
    ends_at: null,
    forfeit_text: null,
    length_weeks: 4,
    members: [member()],
    pause_requested_by: null,
    paused_until: null,
    renewed_at: null,
    renewed_from: null,
    starts_on: null,
    timezone: 'Europe/Copenhagen',
    ...overrides,
  };
}

/** Both synthetic members of a pact, neither signed unless overridden. */
export function twoMembers(a: Partial<Member> = {}, b: Partial<Member> = {}): Member[] {
  return [member(a), member({ user_id: USER_B, display_name: 'user-synthetic-b', ...b })];
}

export function invitePreview(
  overrides: Partial<components['schemas']['InvitePreviewResponse']> = {},
): components['schemas']['InvitePreviewResponse'] {
  return {
    inviter_display_name: 'user-synthetic-b',
    reliability: 87,
    terms: { length_weeks: 4, forfeit_text: null },
    ...overrides,
  };
}

// Planning (W7, wp3-mobile-plan): a week, a member's plan, a session and a reschedule request. Ids follow the
// synthetic UUID pattern above; the week is 2027-03-22 (a Monday) in Europe/Copenhagen.
type Schemas = components['schemas'];

/** The synthetic pact id of `pact()`. */
export const PACT_ID = '00000000-0000-7000-8000-0000000000a1';

export function reschedule(overrides: Partial<Schemas['RescheduleResponse']> = {}): Schemas['RescheduleResponse'] {
  return {
    id: '00000000-0000-7000-8000-0000000000d1',
    new_start_at: '2027-03-24T16:00:00Z',
    requested_at: '2027-03-22T08:00:00Z',
    requested_by: USER_A,
    responded_at: null,
    responded_by: null,
    status: 'pending',
    ...overrides,
  };
}

export function session(overrides: Partial<Schemas['SessionResponse']> = {}): Schemas['SessionResponse'] {
  return {
    id: '00000000-0000-7000-8000-0000000000c1',
    user_id: USER_A,
    pact_id: PACT_ID,
    pact_week_id: '00000000-0000-7000-8000-0000000000b1',
    week_start: '2027-03-22',
    scheduled_day: '2027-03-23',
    slot_start_at: '2027-03-23T07:00:00Z',
    label: 'Workout',
    tags: [],
    status: 'planned',
    rescheduled_from: null,
    reschedule: null,
    started_at: null,
    ended_at: null,
    check_in_mode: null,
    verdict_source: null,
    verified_at: null,
    missed_reason: null,
    dispute_reason: null,
    snap_count: 0,
    reproof_count: 0,
    ...overrides,
  };
}

/**
 * One synthetic slot of a snap set, shaped like `SnapSlot` in features/verify/snaps.ts: declared here so lib imports no
 * feature module (rework round 2, F-m4); a drift fails the typecheck where a test passes it to `snapAreaOf`.
 */
export type SyntheticSnapSlot = { kind: 'missed'; reason: string | null } | { kind: 'unavailable' };

/** One synthetic slot of a snap set for screen 17's snap area: a missed snap by default. No name, no URL. */
export function snapSlot(overrides: { kind?: SyntheticSnapSlot['kind']; reason?: string | null } = {}): SyntheticSnapSlot {
  if (overrides.kind === 'unavailable') return { kind: 'unavailable' };
  return { kind: 'missed', reason: overrides.reason === undefined ? 'window_expired' : overrides.reason };
}

export function memberPlan(overrides: Partial<Schemas['MemberPlanResponse']> = {}): Schemas['MemberPlanResponse'] {
  return {
    user_id: USER_A,
    weekly_target: 3,
    planned: false,
    sessions_visible: true,
    sessions: [],
    source: null,
    placed: 0,
    ...overrides,
  };
}

export function week(overrides: Partial<Schemas['WeekResponse']> = {}): Schemas['WeekResponse'] {
  return {
    pact_id: PACT_ID,
    week_start: '2027-03-22',
    status: 'planning',
    locks_at: '2027-03-21T19:00:00Z',
    locked_at: null,
    week_id: null,
    plans: [memberPlan(), memberPlan({ user_id: USER_B, sessions_visible: false })],
    closed_at: null,
    streak: null,
    ...overrides,
  };
}

// Stats and recap (W8, wp6-streak-recap-mobile): the pact's stats and one week's recap, for the same synthetic pact
// and members. The forfeit text is synthetic; a forfeit never carries an amount (E6-4).
export function pactStats(overrides: Partial<Schemas['PactStatsResponse']> = {}): Schemas['PactStatsResponse'] {
  return {
    pact_id: PACT_ID,
    xp: 120,
    level: 2,
    streak: 3,
    streak_state: 'building',
    milestone: null,
    badges: [],
    members: [
      { user_id: USER_A, reliability: 90, badges: [] },
      { user_id: USER_B, reliability: 80, badges: [] },
    ],
    ...overrides,
  };
}

export function forfeit(overrides: Partial<Schemas['ForfeitResponse']> = {}): Schemas['ForfeitResponse'] {
  return {
    id: '00000000-0000-7000-8000-0000000000e1',
    pact_week_id: '00000000-0000-7000-8000-0000000000b0',
    user_id: USER_B,
    creditor_id: USER_A,
    forfeit_text: 'synthetic-forfeit: one coffee',
    week_start: '2027-03-15',
    created_at: '2027-03-22T00:00:00Z',
    settled_at: null,
    settled_by: null,
    ...overrides,
  };
}

export function weekRecap(overrides: Partial<Schemas['WeekRecapResponse']> = {}): Schemas['WeekRecapResponse'] {
  return {
    pact_id: PACT_ID,
    week_start: '2027-03-15',
    status: 'succeeded',
    closed_at: '2027-03-22T00:00:00Z',
    streak: 3,
    xp: 60,
    members: [
      { user_id: USER_A, target: 3, verified: 2, missed: 0, reliability: 90, rescued: 1 },
      { user_id: USER_B, target: 2, verified: 2, missed: 0, reliability: 80 },
    ],
    forfeits: [],
    ...overrides,
  };
}

/** A synthetic report in the admin queue (W10, wp9-report-block-admin): metadata only, open, not overdue. */
export function adminReport(overrides: Partial<Schemas['AdminReportResponse']> = {}): Schemas['AdminReportResponse'] {
  return {
    id: '00000000-0000-7000-8000-0000000000f1',
    target_kind: 'profile',
    target_id: USER_B,
    pact_id: PACT_ID,
    reason: 'harassment',
    status: 'open',
    created_at: '2026-12-28T09:30:00Z',
    due_at: '2026-12-29T09:30:00Z',
    overdue: false,
    on_hold: false,
    closed_at: null,
    outcome: null,
    ...overrides,
  };
}

// The pair chat (W13a, wp4b-mobile-chat): timeline items and a page, for the same synthetic pact and members. Message
// text is synthetic; the cursors are opaque values built by `opaque()`, as the API's are to a client.
type TimelineItem = Schemas['TimelineItemResponse'];

/** A synthetic text message from the partner (user B) unless overridden. */
export function timelineMessage(overrides: Partial<TimelineItem> = {}): TimelineItem {
  return {
    id: '00000000-0000-7000-8000-000000000c51',
    kind: 'message',
    actor_id: USER_B,
    created_at: '2027-03-23T07:30:00Z',
    body: 'Run at seven?',
    ref_id: null,
    reaction: null,
    ...overrides,
  };
}

/** A synthetic reaction by user A on the message `timelineMessage()` makes unless overridden. */
export function timelineReaction(overrides: Partial<TimelineItem> = {}): TimelineItem {
  return {
    id: '00000000-0000-7000-8000-000000000c61',
    kind: 'reaction',
    actor_id: USER_A,
    created_at: '2027-03-23T07:31:00Z',
    body: null,
    ref_id: '00000000-0000-7000-8000-000000000c51',
    reaction: 'thumbs_up',
    ...overrides,
  };
}

/** One page of the thread, oldest first; no cursors unless given. */
export function timelinePage(
  items: TimelineItem[] = [],
  { older = null, newer = null }: { older?: string | null; newer?: string | null } = {},
): Schemas['TimelinePageResponse'] {
  return { items, older, newer };
}
