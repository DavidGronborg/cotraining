// The stats and recap calls: URL and bearer per call, the shape guards and the error kinds. Negative control 1's
// guard half lives here: a `streak_state` outside the five the app draws is a `shape` error, never a stats answer.
import { STREAK_STATES } from '../../components/PactBand';
import { BASE, forfeit, opaque, PACT_ID, pactStats, response, weekRecap } from '../testing/fixtures';
import { ApiError } from './http';
import { asPactStats, asWeekRecap, getPactStats, getWeekRecap, rescuedOf, statsErrorKind } from './stats';

const bearer = opaque('access');

function fetchWith(status: number, body?: unknown) {
  return jest.fn().mockResolvedValue(response(status, body));
}

function sent(fetchImpl: jest.Mock) {
  const [url, init] = fetchImpl.mock.calls[0];
  return { url, method: init.method, body: init.body, auth: init.headers.Authorization };
}

async function kindOf(p: Promise<unknown>): Promise<string> {
  try {
    await p;
  } catch (err) {
    return statsErrorKind(err);
  }
  throw new Error('expected a refusal');
}

describe('the stats calls', () => {
  it('reads the pact stats with the bearer', async () => {
    const fetchImpl = fetchWith(200, pactStats());
    await expect(getPactStats(BASE, bearer, PACT_ID, fetchImpl)).resolves.toEqual(pactStats());
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/pacts/${PACT_ID}/stats`,
      method: 'GET',
      body: undefined,
      auth: `Bearer ${bearer}`,
    });
  });

  it('reads a week recap by its Monday', async () => {
    const fetchImpl = fetchWith(200, weekRecap());
    await expect(getWeekRecap(BASE, bearer, PACT_ID, '2027-03-15', fetchImpl)).resolves.toEqual(weekRecap());
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/pacts/${PACT_ID}/weeks/2027-03-15/recap`,
      method: 'GET',
      body: undefined,
      auth: `Bearer ${bearer}`,
    });
  });

  it('encodes the ids it puts in a path', async () => {
    const fetchImpl = fetchWith(200, weekRecap());
    await getWeekRecap(BASE, bearer, 'a/b', '2027-03-15', fetchImpl);
    expect(sent(fetchImpl).url).toBe(`${BASE}/v1/pacts/a%2Fb/weeks/2027-03-15/recap`);
  });
});

describe('the stats guard (negative control 1, guard half)', () => {
  it.each(STREAK_STATES)('accepts the streak state %s', (state) => {
    expect(asPactStats(pactStats({ streak_state: state })).streak_state).toBe(state);
  });

  it('refuses a streak state the app does not draw as a shape error', async () => {
    const fetchImpl = fetchWith(200, pactStats({ streak_state: 'frozen' }));
    expect(await kindOf(getPactStats(BASE, bearer, PACT_ID, fetchImpl))).toBe('shape');
  });

  it('refuses an answer with a field missing', () => {
    const { xp: _xp, ...rest } = pactStats();
    expect(() => asPactStats(rest)).toThrow(ApiError);
    expect(() => asPactStats({ ...pactStats(), members: [{ user_id: 'x' }] })).toThrow(ApiError);
  });
});

describe('the recap guard', () => {
  it('accepts a recap with a forfeit', () => {
    expect(asWeekRecap(weekRecap({ forfeits: [forfeit()] })).forfeits).toHaveLength(1);
  });

  it('reads an absent rescued count as 0', () => {
    const recap = asWeekRecap(weekRecap());
    expect(recap.members.map(rescuedOf)).toEqual([1, 0]);
  });

  it('refuses a recap with a field missing', () => {
    const { members: _m, ...rest } = weekRecap();
    expect(() => asWeekRecap(rest)).toThrow(ApiError);
    expect(() => asWeekRecap({ ...weekRecap(), forfeits: [{}] })).toThrow(ApiError);
  });
});

describe('statsErrorKind', () => {
  it.each([
    [404, 'not-found'],
    [503, 'unavailable'],
    [500, 'other'],
  ] as const)('reads %d as %s', async (status, kind) => {
    expect(await kindOf(getPactStats(BASE, bearer, PACT_ID, fetchWith(status, { detail: 'x' })))).toBe(kind);
  });

  it('reads no answer as network', async () => {
    const fetchImpl = jest.fn().mockRejectedValue(new TypeError('offline'));
    expect(await kindOf(getPactStats(BASE, bearer, PACT_ID, fetchImpl))).toBe('network');
  });

  it('reads anything else as other', () => {
    expect(statsErrorKind(new Error('x'))).toBe('other');
  });
});
