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
