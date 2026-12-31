import { BASE, opaque, response, session } from '../testing/fixtures';
import {
  approveSession,
  CHECKIN_CODES,
  checkinErrorKind,
  disputeSession,
  endSession,
  getSession,
  startCameraSession,
  startSession,
} from './checkin';
import { ApiError } from './http';

const bearer = opaque('access');
const ID = session().id;

function fetchOk(body: unknown) {
  return jest.fn().mockResolvedValue(response(200, body));
}

function sent(fetchImpl: jest.Mock) {
  const [url, init] = fetchImpl.mock.calls[0];
  return { url, method: init.method, body: init.body, auth: init.headers.Authorization };
}

describe('the check-in calls', () => {
  it('reads one session', async () => {
    const fetchImpl = fetchOk(session());
    await expect(getSession(BASE, bearer, ID, fetchImpl)).resolves.toEqual(session());
    expect(sent(fetchImpl)).toEqual({ url: `${BASE}/v1/sessions/${ID}`, method: 'GET', body: undefined, auth: `Bearer ${bearer}` });
  });

  it.each([
    ['start', startSession],
    ['end', endSession],
    ['approve', approveSession],
  ] as const)('posts %s with no body', async (action, call) => {
    const fetchImpl = fetchOk(session({ status: 'live' }));
    await expect(call(BASE, bearer, ID, fetchImpl)).resolves.toMatchObject({ status: 'live' });
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/sessions/${ID}/${action}`,
      method: 'POST',
      body: undefined,
      auth: `Bearer ${bearer}`,
    });
  });

  it('posts the camera Start with its planned length and consent version (W15a)', async () => {
    const fetchImpl = fetchOk(session({ status: 'live', check_in_mode: 'camera' }));
    const body = { planned_minutes: 45, consent_version: 's1-1', consent_locale: 'en' as const };
    await expect(startCameraSession(BASE, bearer, ID, body, fetchImpl)).resolves.toMatchObject({ status: 'live' });
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/sessions/${ID}/start`,
      method: 'POST',
      body: JSON.stringify(body),
      auth: `Bearer ${bearer}`,
    });
  });

  it('posts a dispute with its reason', async () => {
    const fetchImpl = fetchOk(session({ status: 'disputed', dispute_reason: 'synthetic reason' }));
    await disputeSession(BASE, bearer, ID, 'synthetic reason', fetchImpl);
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/sessions/${ID}/dispute`,
      method: 'POST',
      body: JSON.stringify({ reason: 'synthetic reason' }),
      auth: `Bearer ${bearer}`,
    });
  });

  it('escapes the session id in the path', async () => {
    const fetchImpl = fetchOk(session());
    await getSession(BASE, bearer, 'a/b', fetchImpl);
    expect(sent(fetchImpl).url).toBe(`${BASE}/v1/sessions/a%2Fb`);
  });

  it('refuses a body that is not a session', async () => {
    const fetchImpl = fetchOk({ id: 1 });
    await expect(startSession(BASE, bearer, ID, fetchImpl)).rejects.toMatchObject({ kind: 'shape' });
  });
});

describe('checkinErrorKind', () => {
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
    expect(checkinErrorKind(err)).toBe(kind);
  });

  it.each(CHECKIN_CODES.map((c) => [c]))('the 409 code %s reads by name', (code) => {
    expect(checkinErrorKind(new ApiError('http', 'x', 409, code))).toBe(code);
  });
});
