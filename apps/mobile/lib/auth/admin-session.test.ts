// The admin token lives in memory for its lifetime only (W10, ARCHITECTURE 6: 15 minutes, no refresh).
import { readFileSync } from 'fs';
import { join } from 'path';

import { opaque } from '../testing/fixtures';
import { useAdminSession, validAdminToken } from './admin-session';

const NOW = Date.UTC(2026, 11, 28, 9, 30);
const LIFETIME_S = 900;

afterEach(() => useAdminSession.getState().clear());

describe('the admin session', () => {
  it('holds the token until its expiry, and not at or after it', () => {
    const token = opaque('admin');
    useAdminSession.getState().set(token, LIFETIME_S, NOW);
    const state = useAdminSession.getState();
    expect(validAdminToken(state, NOW)).toBe(token);
    expect(validAdminToken(state, NOW + LIFETIME_S * 1000 - 1)).toBe(token);
    expect(validAdminToken(state, NOW + LIFETIME_S * 1000)).toBeNull();
  });

  it('is gone after clear', () => {
    useAdminSession.getState().set(opaque('admin'), LIFETIME_S, NOW);
    useAdminSession.getState().clear();
    expect(useAdminSession.getState().token).toBeNull();
    expect(validAdminToken(useAdminSession.getState(), NOW)).toBeNull();
  });

  it('imports no storage: the token is never persisted', () => {
    const source = readFileSync(join(__dirname, 'admin-session.ts'), 'utf8');
    expect(source.match(/from '[^']+'/g)).toEqual(["from 'zustand'"]);
    expect(source).not.toMatch(/persist\(/);
  });
});
