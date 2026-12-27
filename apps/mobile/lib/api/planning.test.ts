import { BASE, opaque, PACT_ID, response, session, week } from '../testing/fixtures';
import { ApiError } from './http';
import {
  getCurrentWeek,
  getWeek,
  PLANNING_CODES,
  planningErrorKind,
  putWeekPlan,
  requestReschedule,
  respondReschedule,
} from './planning';

const bearer = opaque('access');

function fetchOk(body: unknown) {
  return jest.fn().mockResolvedValue(response(200, body));
}

function sent(fetchImpl: jest.Mock) {
  const [url, init] = fetchImpl.mock.calls[0];
  return { url, method: init.method, body: init.body, auth: init.headers.Authorization };
}

describe('the planning calls', () => {
  it('reads the current week', async () => {
    const fetchImpl = fetchOk(week());
    await expect(getCurrentWeek(BASE, bearer, PACT_ID, fetchImpl)).resolves.toEqual(week());
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/pacts/${PACT_ID}/weeks/current`,
      method: 'GET',
      body: undefined,
      auth: `Bearer ${bearer}`,
    });
  });

  it('reads a week by its Monday', async () => {
    const fetchImpl = fetchOk(week({ week_start: '2027-03-29' }));
    await getWeek(BASE, bearer, PACT_ID, '2027-03-29', fetchImpl);
    expect(sent(fetchImpl)).toMatchObject({ url: `${BASE}/v1/pacts/${PACT_ID}/weeks/2027-03-29`, method: 'GET' });
  });

  it('puts the whole plan of a week', async () => {
    const fetchImpl = fetchOk(week());
    const slots = [{ start_at: '2027-03-23T07:00:00Z', label: 'Workout', tags: [] }];
    await putWeekPlan(BASE, bearer, PACT_ID, '2027-03-22', slots, fetchImpl);
    expect(sent(fetchImpl)).toEqual({
      url: `${BASE}/v1/pacts/${PACT_ID}/weeks/2027-03-22/plan`,
      method: 'PUT',
      body: JSON.stringify({ slots }),
      auth: `Bearer ${bearer}`,
    });
  });

  it('asks for a reschedule and answers one', async () => {
    const s = session();
    const ask = fetchOk(s);
    await expect(requestReschedule(BASE, bearer, s.id, '2027-03-24T16:00:00Z', ask)).resolves.toEqual(s);
    expect(sent(ask)).toEqual({
      url: `${BASE}/v1/sessions/${s.id}/reschedule`,
      method: 'POST',
      body: '{"new_start_at":"2027-03-24T16:00:00Z"}',
      auth: `Bearer ${bearer}`,
    });
    const answer = fetchOk(s);
    await respondReschedule(BASE, bearer, s.id, false, answer);
    expect(sent(answer)).toMatchObject({
      url: `${BASE}/v1/sessions/${s.id}/reschedule/respond`,
      method: 'POST',
      body: '{"approve":false}',
    });
  });

  it('refuses a week body without plans, and a session body without a start', async () => {
    const { plans: _plans, ...noPlans } = week();
    await expect(getCurrentWeek(BASE, bearer, PACT_ID, fetchOk(noPlans))).rejects.toMatchObject({ kind: 'shape' });
    const { slot_start_at: _start, ...noStart } = session();
    await expect(requestReschedule(BASE, bearer, 'x', 'y', fetchOk(noStart))).rejects.toMatchObject({ kind: 'shape' });
  });
});

describe('planningErrorKind', () => {
  it.each([
    ['a network failure', new ApiError('network', 'down'), 'network'],
    ['a 503', new ApiError('unavailable', 'x', 503), 'unavailable'],
    ['a 404', new ApiError('not-found', 'x', 404), 'not-found'],
    ['a shape error', new ApiError('shape', 'x', 200), 'shape'],
    ['a known 409 code', new ApiError('http', 'x', 409, 'quota_exhausted'), 'quota_exhausted'],
    ['an unknown 409 code', new ApiError('http', 'x', 409, 'something_new'), 'conflict'],
    ['a 409 without a code', new ApiError('http', 'x', 409), 'conflict'],
    ['a 500', new ApiError('http', 'x', 500), 'other'],
    ['not an ApiError', new Error('x'), 'other'],
  ])('%s reads %s', (_what, err, kind) => {
    expect(planningErrorKind(err)).toBe(kind);
  });

  it('knows the nineteen codes of W6 decision 7', () => {
    expect(new Set(PLANNING_CODES).size).toBe(19);
  });
});
