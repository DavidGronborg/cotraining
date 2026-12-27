import { BASE, opaque, response, session, USER_B } from '../testing/fixtures';
import { ApiError } from './http';
import { RESCUE_CODES, rescueErrorKind, rescueSession } from './rescue';

const bearer = opaque('access');
const ID = session().id;

function sent(fetchImpl: jest.Mock) {
  const [url, init] = fetchImpl.mock.calls[0];
  return { url, method: init.method, body: init.body, auth: init.headers.Authorization };
}

describe('the rescue call', () => {
  it('posts the claim with no body and reads the answer as a session', async () => {
    const answer = session({ id: 'synthetic-rescue-1', user_id: USER_B, status: 'due', label: '', rescue_of: ID });
    const fetchImpl = jest.fn().mockResolvedValue(response(200, answer));
    await expect(rescueSession(BASE, bearer, ID, fetchImpl)).resolves.toEqual(answer);
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/sessions/${ID}/rescue`,
      method: 'POST',
      body: undefined,
      auth: `Bearer ${bearer}`,
    });
  });

  it('escapes the session id in the path', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, session()));
    await rescueSession(BASE, bearer, 'a/b', fetchImpl);
    expect(sent(fetchImpl).url).toBe(`${BASE}/v1/sessions/a%2Fb/rescue`);
  });

  it('refuses a body that is not a session', async () => {
    const fetchImpl = jest.fn().mockResolvedValue(response(200, { id: 1 }));
    await expect(rescueSession(BASE, bearer, ID, fetchImpl)).rejects.toMatchObject({ kind: 'shape' });
  });
});

describe('rescueErrorKind', () => {
  it.each([
    ['no answer', new ApiError('network', 'offline'), 'network'],
    ['503', new ApiError('unavailable', 'x', 503), 'unavailable'],
    ['a bad body', new ApiError('shape', 'x', 200), 'shape'],
    ['404', new ApiError('not-found', 'x', 404), 'not-found'],
    ['an unknown 409 code', new ApiError('http', 'x', 409, 'something_new'), 'conflict'],
    ['a 409 with no code', new ApiError('http', 'x', 409), 'conflict'],
    ['a 500', new ApiError('http', 'x', 500), 'other'],
    ['not an ApiError', new Error('x'), 'other'],
  ])('%s reads as %s', (_what, err, kind) => {
    expect(rescueErrorKind(err)).toBe(kind);
  });

  it.each(RESCUE_CODES.map((c) => [c]))('the 409 code %s reads by name', (code) => {
    expect(rescueErrorKind(new ApiError('http', 'x', 409, code))).toBe(code);
  });

  it('knows the six codes of the rescue route', () => {
    expect([...RESCUE_CODES].sort()).toEqual(
      ['already_rescued', 'no_rescue_available', 'not_rescuable', 'owner_cannot_rescue', 'pact_not_active', 'window_closed'].sort(),
    );
  });
});
