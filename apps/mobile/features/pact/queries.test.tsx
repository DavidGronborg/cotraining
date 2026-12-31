import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { ApiError } from '../../lib/api/http';
import * as api from '../../lib/api/pact';
import { useSession } from '../../lib/auth/session';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { invitePreview, member, opaque, pact, twoMembers, USER_A, USER_B } from '../../lib/testing/fixtures';
import {
  currentPact,
  PACTS_KEY,
  sides,
  useAcceptInvite,
  useCreatePact,
  useCurrentPact,
  useInvitePreview,
  useIssueInvite,
  useSignPact,
} from './queries';
import { CONSENT_TEXT_VERSION } from './rules';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({
  ...jest.requireActual('../../lib/api/pact'),
  listPacts: jest.fn(),
  createPact: jest.fn(),
  issueInvite: jest.fn(),
  signPact: jest.fn(),
  previewInvite: jest.fn(),
  acceptInvite: jest.fn(),
}));

const mocked = api as jest.Mocked<typeof api>;
const realAuthed = useSession.getState().authed;
const bearer = opaque('access');

let client: QueryClient;
function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: Infinity } } });
  useSession.setState({ authed: async (call) => call(bearer) });
});

afterEach(async () => {
  client.clear();
  useSession.setState({ authed: realAuthed });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('currentPact', () => {
  it('is null for no pacts, and for ended pacts only', () => {
    expect(currentPact(undefined)).toBeNull();
    expect(currentPact([])).toBeNull();
    expect(currentPact([pact({ status: 'ended' })])).toBeNull();
  });

  it.each(['pending', 'active', 'paused', 'completed'])('counts a %s pact', (status) => {
    const p = pact({ status });
    expect(currentPact([pact({ id: 'ended-1', status: 'ended' }), p])).toBe(p);
  });

  // The server lists pacts oldest first (ORDER BY created_at, id) and does not hold a user to one pact.
  it('a pact just joined beats the older pact I sat alone in, in server order', () => {
    const mine = pact({ id: 'own-1', created_at: '2026-12-01T10:00:00Z', members: [member({ joined_at: '2026-12-01T10:00:00Z' })] });
    const joined = pact({
      id: 'joined-1',
      created_at: '2026-11-20T10:00:00Z',
      created_by: USER_B,
      members: [member({ user_id: USER_B, joined_at: '2026-11-20T10:00:00Z' }), member({ joined_at: '2026-12-05T10:00:00Z' })],
    });
    const serverOrder = [joined, mine].sort((a, b) => a.created_at.localeCompare(b.created_at));
    expect(serverOrder[0]).toBe(joined);
    expect(currentPact(serverOrder)).toBe(joined);
    expect(currentPact([mine, joined])).toBe(joined);
  });

  it('a running pact beats a completed one, whatever the order (a renewal beside the old pact)', () => {
    const done = pact({ id: 'done-1', status: 'completed', created_at: '2026-10-01T10:00:00Z', members: twoMembers() });
    const renewed = pact({
      id: 'renew-1',
      status: 'pending',
      created_at: '2026-12-01T10:00:00Z',
      members: [member({ joined_at: '2026-10-01T10:00:00Z' })],
    });
    expect(currentPact([done, renewed])).toBe(renewed);
    expect(currentPact([renewed, done])).toBe(renewed);
  });

  it('with equal join times the newer pact wins', () => {
    const older = pact({ id: 'a-1', created_at: '2026-12-01T10:00:00Z', members: [member({ joined_at: '2026-11-01T10:00:00Z' })] });
    const newer = pact({ id: 'a-2', created_at: '2026-12-02T10:00:00Z', members: [member({ joined_at: '2026-11-01T10:00:00Z' })] });
    expect(currentPact([older, newer])).toBe(newer);
  });
});

describe('sides', () => {
  it('knows me and my partner when the profile is read', () => {
    const p = pact({ members: twoMembers() });
    const s = sides(p, USER_A);
    expect(s).toMatchObject({ known: true, alone: false });
    expect(s.mine?.user_id).toBe(USER_A);
    expect(s.partner?.user_id).toBe(USER_B);
  });

  it('with the profile unread, two members are not alone (a partner exists, nobody is named)', () => {
    expect(sides(pact({ members: twoMembers() }), undefined)).toEqual({ known: false, alone: false });
  });

  it('with the profile unread, one member or a partner who left is alone', () => {
    expect(sides(pact(), undefined)).toEqual({ known: false, alone: true });
    expect(sides(pact({ members: twoMembers({}, { left_at: '2026-12-03T10:00:00Z' }) }), undefined).alone).toBe(true);
    expect(sides(pact({ members: twoMembers({}, { left_at: '2026-12-03T10:00:00Z' }) }), USER_A).alone).toBe(true);
  });
});

/** Every query key, query data, mutation variable and mutation result in a client, as one string. */
function cacheText(qc: QueryClient): string {
  return JSON.stringify({
    queries: qc.getQueryCache().getAll().map((q) => ({ key: q.queryKey, data: q.state.data })),
    mutations: qc.getMutationCache().getAll().map((m) => ({ key: m.options.mutationKey, vars: m.state.variables, data: m.state.data })),
  });
}

describe('the pact hooks', () => {
  it('useCurrentPact reads the list through authed with the bearer', async () => {
    mocked.listPacts.mockResolvedValue([pact({ status: 'active' })]);
    const { result } = await renderHook(() => useCurrentPact(), { wrapper });
    await waitFor(() => expect(result.current.pact?.status).toBe('active'));
    expect(mocked.listPacts).toHaveBeenCalledWith('http://api.synthetic.test', bearer);
  });

  it('useCurrentPact is null with only ended pacts', async () => {
    mocked.listPacts.mockResolvedValue([pact({ status: 'ended' })]);
    const { result } = await renderHook(() => useCurrentPact(), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(result.current.pact).toBeNull();
  });

  it('does not call the API while disabled', async () => {
    await renderHook(() => useCurrentPact(false), { wrapper });
    expect(mocked.listPacts).not.toHaveBeenCalled();
  });

  it('creating a pact sends the default length, puts the pact in the list and invalidates it', async () => {
    const created = pact();
    mocked.createPact.mockResolvedValue(created);
    mocked.listPacts.mockResolvedValue([created]);
    const invalidate = jest.spyOn(client, 'invalidateQueries');
    const { result } = await renderHook(() => useCreatePact(), { wrapper });
    await act(async () => {
      await result.current.mutateAsync();
    });
    expect(mocked.createPact).toHaveBeenCalledWith('http://api.synthetic.test', bearer, { length_weeks: 4 });
    expect(client.getQueryData(PACTS_KEY)).toEqual([created]);
    expect(invalidate).toHaveBeenCalledWith({ queryKey: PACTS_KEY });
  });

  it('accepting an invite puts the joined pact in the list', async () => {
    const joined = pact({ members: twoMembers() });
    mocked.acceptInvite.mockResolvedValue(joined);
    mocked.listPacts.mockResolvedValue([joined]);
    const code = opaque('invite');
    const { result } = await renderHook(() => useAcceptInvite(code), { wrapper });
    await act(async () => {
      await result.current.mutateAsync();
    });
    expect(mocked.acceptInvite).toHaveBeenCalledWith('http://api.synthetic.test', bearer, code);
    expect(client.getQueryData(PACTS_KEY)).toEqual([joined]);
  });

  it('signing sends the weekly target and the receive-consent version and locale, and a refusal reads the pacts again', async () => {
    mocked.signPact.mockRejectedValue(new ApiError('http', 'x', 409));
    mocked.listPacts.mockResolvedValue([pact()]);
    const invalidate = jest.spyOn(client, 'invalidateQueries');
    const { result } = await renderHook(() => useSignPact(pact().id), { wrapper });
    await act(async () => {
      await result.current.mutateAsync(3).catch(() => undefined);
    });
    expect(mocked.signPact).toHaveBeenCalledWith('http://api.synthetic.test', bearer, pact().id, {
      weekly_target: 3,
      consent_version: CONSENT_TEXT_VERSION,
      consent_locale: 'da',
    });
    expect(invalidate).toHaveBeenCalledWith({ queryKey: PACTS_KEY });
  });

  it('signing sends the language the app shows when Sign is pressed: en (F-m5)', async () => {
    mocked.signPact.mockResolvedValue(pact());
    mocked.listPacts.mockResolvedValue([pact()]);
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    const { result } = await renderHook(() => useSignPact(pact().id), { wrapper });
    await act(async () => {
      await result.current.mutateAsync(4);
    });
    expect(mocked.signPact.mock.calls[0][3]).toEqual({ weekly_target: 4, consent_version: CONSENT_TEXT_VERSION, consent_locale: 'en' });
  });

  it('a language switch while the bearer is fetched does not change the signed locale (F-m8)', async () => {
    mocked.signPact.mockResolvedValue(pact());
    mocked.listPacts.mockResolvedValue([pact()]);
    useSession.setState({
      authed: async (call) => {
        await useLocaleStore.getState().setLocale('en');
        return call(bearer);
      },
    });
    const { result } = await renderHook(() => useSignPact(pact().id), { wrapper });
    await act(async () => {
      await result.current.mutateAsync(2);
    });
    expect(mocked.signPact.mock.calls[0][3].consent_locale).toBe('da');
  });

  it('an issued invite is in no query key, query data or mutation once the screen lets go of it', async () => {
    const code = opaque('invite');
    mocked.issueInvite.mockResolvedValue({ code, expires_at: '2026-12-31T00:00:00Z' });
    const { result, unmount } = await renderHook(() => useIssueInvite(), { wrapper });
    await act(async () => {
      await result.current.mutateAsync(pact().id);
    });
    // Never in the query cache, key or data, even while the screen holds it.
    expect(JSON.stringify(client.getQueryCache().getAll().map((q) => [q.queryKey, q.state.data]))).not.toContain(code);
    // The mutation's own answer is dropped once nobody observes it (gcTime 0).
    await act(async () => {
      unmount();
    });
    await waitFor(() => expect(cacheText(client)).not.toContain(code));
  });

  it('a previewed code leaves the query cache, key and all, when the preview unmounts', async () => {
    const code = opaque('invite');
    mocked.previewInvite.mockResolvedValue(invitePreview());
    const { result, unmount } = await renderHook(() => useInvitePreview(code), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    await act(async () => {
      unmount();
    });
    expect(cacheText(client)).not.toContain(code);
  });

  it('the preview is not retried on an expired code', async () => {
    const qc = new QueryClient(); // the app's defaults: retries on
    mocked.previewInvite.mockRejectedValue(new ApiError('not-found', 'x', 404));
    const { result } = await renderHook(() => useInvitePreview(opaque('invite')), {
      wrapper: ({ children }: { children: ReactNode }) => <QueryClientProvider client={qc}>{children}</QueryClientProvider>,
    });
    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(mocked.previewInvite).toHaveBeenCalledTimes(1);
    qc.clear();
  });

  it('the preview resolves the public answer', async () => {
    mocked.previewInvite.mockResolvedValue(invitePreview());
    const { result } = await renderHook(() => useInvitePreview(opaque('invite')), { wrapper });
    await waitFor(() => expect(result.current.data).toEqual(invitePreview()));
    expect(mocked.previewInvite).toHaveBeenCalledWith('http://api.synthetic.test', opaque('invite'));
  });
});
