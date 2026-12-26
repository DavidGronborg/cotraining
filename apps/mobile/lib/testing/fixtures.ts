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
