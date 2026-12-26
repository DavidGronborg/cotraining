import { readFileSync } from 'fs';
import { join } from 'path';

import { opaque } from '../testing/fixtures';
import { usePendingInvite } from './pending-invite';

afterEach(() => usePendingInvite.getState().clear());

describe('the pending invite', () => {
  it('starts empty', () => {
    expect(usePendingInvite.getState().code).toBeNull();
    expect(usePendingInvite.getState().take()).toBeNull();
  });

  it('gives the held code once, then nothing', () => {
    usePendingInvite.getState().hold(opaque('invite'));
    expect(usePendingInvite.getState().take()).toBe(opaque('invite'));
    expect(usePendingInvite.getState().take()).toBeNull();
    expect(usePendingInvite.getState().code).toBeNull();
  });

  it('keeps only the newest link', () => {
    usePendingInvite.getState().hold(opaque('invite-1'));
    usePendingInvite.getState().hold(opaque('invite-2'));
    expect(usePendingInvite.getState().take()).toBe(opaque('invite-2'));
  });

  it('clear empties it', () => {
    usePendingInvite.getState().hold(opaque('invite'));
    usePendingInvite.getState().clear();
    expect(usePendingInvite.getState().code).toBeNull();
  });

  it('lives in memory only: the module imports no storage', () => {
    const text = readFileSync(join(__dirname, 'pending-invite.ts'), 'utf8').replace(/\r\n/g, '\n');
    const imports = [...text.matchAll(/from '([^']+)'/g)].map((m) => m[1]);
    expect(imports).toEqual(['zustand']);
  });
});
