// The Expo push token: from the EAS project id, never without one, and a refusal is a state, not a throw.
import { opaque } from '../testing/fixtures';
import { type TokenDeps, readPushToken } from './token';

const PROJECT = '00000000-0000-4000-8000-000000000000';

function deps(getToken: TokenDeps['getToken'], projectId: () => string | undefined = () => PROJECT) {
  return { projectId, getToken: jest.fn(getToken) };
}

describe('readPushToken', () => {
  it('asks for the token with the project id', async () => {
    const d = deps(async () => ({ data: opaque('expo-token') }));
    await expect(readPushToken(d)).resolves.toEqual({ ok: true, token: opaque('expo-token') });
    expect(d.getToken).toHaveBeenCalledWith({ projectId: PROJECT });
  });

  it('makes no call without a project id', async () => {
    const d = deps(async () => ({ data: opaque('expo-token') }), () => undefined);
    await expect(readPushToken(d)).resolves.toEqual({ ok: false, reason: 'no-project-id' });
    expect(d.getToken).not.toHaveBeenCalled();
  });

  it('a rejected call is unavailable', async () => {
    const d = deps(async () => {
      throw new Error('synthetic: no aps-environment');
    });
    await expect(readPushToken(d)).resolves.toEqual({ ok: false, reason: 'unavailable' });
  });

  it('a token of exactly the 200-character limit is taken', async () => {
    const token = 'x'.repeat(200);
    await expect(readPushToken(deps(async () => ({ data: token })))).resolves.toEqual({ ok: true, token });
  });

  it.each([undefined, null, {}, { data: '' }, { data: 7 }, { data: 'x'.repeat(201) }])(
    'an answer of %p is unavailable',
    async (answer) => {
      await expect(readPushToken(deps(async () => answer as never))).resolves.toEqual({
        ok: false,
        reason: 'unavailable',
      });
    },
  );
});
