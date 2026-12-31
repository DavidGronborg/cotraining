// The chat hooks: page one on mount and the older page on demand, a refetch after a send and after a reaction, no retry
// on a 404, no refetch interval, and no message text in any query key or, once unobserved, the mutation cache.
import { focusManager, onlineManager, QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, renderHook, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import * as api from '../../lib/api/chat';
import { ApiError } from '../../lib/api/http';
import { useSession } from '../../lib/auth/session';
import { opaque, PACT_ID, timelineMessage, timelinePage } from '../../lib/testing/fixtures';
import { chatKey, useAddReaction, useChatThread, useSendMessage } from './queries';
import { CHAT_PAGE_LIMIT } from './rules';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/chat', () => ({
  ...jest.requireActual('../../lib/api/chat'),
  getTimeline: jest.fn(),
  sendMessage: jest.fn(),
  addReaction: jest.fn(),
}));

const mocked = api as jest.Mocked<typeof api>;
const realAuthed = useSession.getState().authed;
const bearer = opaque('access');
const BASE = 'http://api.synthetic.test';
const OLDER = opaque('older');
const TEXT = 'synthetic-words-for-the-key-check';

let client: QueryClient;
function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ authed: async (call) => call(bearer) });
  mocked.getTimeline.mockImplementation(async (_b, _t, _p, { before } = {}) =>
    api.asTimelinePage(before === undefined ? timelinePage([timelineMessage()], { older: OLDER }) : timelinePage([])),
  );
  mocked.sendMessage.mockImplementation(async () => api.asTimelineItem(timelineMessage({ body: TEXT })));
  mocked.addReaction.mockImplementation(async () => api.asTimelineItem(timelineMessage()));
});

afterEach(() => {
  client.clear();
  useSession.setState({ authed: realAuthed });
});

describe('useChatThread', () => {
  it('reads the newest page on mount, and the older page on demand', async () => {
    const { result } = await renderHook(() => useChatThread(PACT_ID), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    expect(mocked.getTimeline).toHaveBeenCalledWith(BASE, bearer, PACT_ID, { before: undefined, limit: CHAT_PAGE_LIMIT });
    expect(result.current.hasNextPage).toBe(true);
    await act(async () => {
      await result.current.fetchNextPage();
    });
    expect(mocked.getTimeline).toHaveBeenLastCalledWith(BASE, bearer, PACT_ID, { before: OLDER, limit: CHAT_PAGE_LIMIT });
    await waitFor(() => expect(result.current.data?.pages).toHaveLength(2));
    expect(result.current.hasNextPage).toBe(false);
  });

  it('does not read without a pact', async () => {
    await renderHook(() => useChatThread(undefined), { wrapper });
    expect(mocked.getTimeline).not.toHaveBeenCalled();
  });

  it('never sets a refetch interval, and switches the focus and reconnect refetches off by name (no polling)', async () => {
    await renderHook(() => useChatThread(PACT_ID), { wrapper });
    const query = client.getQueryCache().find({ queryKey: chatKey(PACT_ID) });
    expect(query).toBeDefined();
    const options = query?.options as Record<string, unknown>;
    expect(options.refetchInterval).toBeUndefined();
    // TanStack reads an unset option as on (review F-m4): the hook must say false.
    expect(options.refetchOnWindowFocus).toBe(false);
    expect(options.refetchOnReconnect).toBe(false);
  });

  it('reads nothing when the app regains focus or the network (review F-m4)', async () => {
    const { result } = await renderHook(() => useChatThread(PACT_ID), { wrapper });
    await waitFor(() => expect(result.current.isSuccess).toBe(true));
    const calls = mocked.getTimeline.mock.calls.length;
    try {
      await act(async () => {
        focusManager.setFocused(false);
        onlineManager.setOnline(false);
      });
      await act(async () => {
        focusManager.setFocused(true);
        onlineManager.setOnline(true);
      });
      expect(mocked.getTimeline.mock.calls.length).toBe(calls);
    } finally {
      focusManager.setFocused(undefined);
      onlineManager.setOnline(true);
    }
  });

  it('does not ask again after a 404', async () => {
    // The client's default `retry: false` is overridden by the hook's own rule; give it its delay-free chance.
    client = new QueryClient({ defaultOptions: { queries: { retryDelay: 0, gcTime: Infinity } } });
    mocked.getTimeline.mockRejectedValue(new ApiError('not-found', 'GET /v1/pacts/x/timeline answered 404', 404));
    const { result } = await renderHook(() => useChatThread(PACT_ID), { wrapper });
    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(mocked.getTimeline).toHaveBeenCalledTimes(1);
  });

  it('asks again, twice, after a network failure', async () => {
    client = new QueryClient({ defaultOptions: { queries: { retryDelay: 0, gcTime: Infinity } } });
    mocked.getTimeline.mockRejectedValue(new ApiError('network', 'offline'));
    const { result } = await renderHook(() => useChatThread(PACT_ID), { wrapper });
    await waitFor(() => expect(result.current.isError).toBe(true));
    expect(mocked.getTimeline).toHaveBeenCalledTimes(3);
  });
});

describe('the chat writes', () => {
  async function mounted() {
    const hook = await renderHook(
      () => ({ thread: useChatThread(PACT_ID), send: useSendMessage(PACT_ID), react: useAddReaction(PACT_ID) }),
      { wrapper },
    );
    await waitFor(() => expect(hook.result.current.thread.isSuccess).toBe(true));
    return hook;
  }

  it('a send posts the text and reads the thread once more', async () => {
    const { result } = await mounted();
    const before = mocked.getTimeline.mock.calls.length;
    await act(async () => {
      await result.current.send.mutateAsync(TEXT);
    });
    expect(mocked.sendMessage).toHaveBeenCalledWith(BASE, bearer, PACT_ID, TEXT);
    await waitFor(() => expect(mocked.getTimeline.mock.calls.length).toBe(before + 1));
  });

  it('a reaction posts the code on the item and reads the thread once more', async () => {
    const { result } = await mounted();
    const before = mocked.getTimeline.mock.calls.length;
    await act(async () => {
      await result.current.react.mutateAsync({ itemId: timelineMessage().id, reaction: 'strong' });
    });
    expect(mocked.addReaction).toHaveBeenCalledWith(BASE, bearer, timelineMessage().id, 'strong');
    await waitFor(() => expect(mocked.getTimeline.mock.calls.length).toBe(before + 1));
  });

  it('a failed send does not read the thread again', async () => {
    const { result } = await mounted();
    const before = mocked.getTimeline.mock.calls.length;
    mocked.sendMessage.mockRejectedValueOnce(new ApiError('http', 'POST answered 409', 409, 'chat_closed'));
    await act(async () => {
      await result.current.send.mutateAsync(TEXT).catch(() => undefined);
    });
    expect(mocked.getTimeline.mock.calls.length).toBe(before);
  });

  it('holds the sent text in no query key, and drops it from the mutation cache once unobserved', async () => {
    const { result, unmount } = await mounted();
    await act(async () => {
      await result.current.send.mutateAsync(TEXT);
    });
    expect(JSON.stringify(client.getQueryCache().getAll().map((q) => q.queryKey))).not.toContain(TEXT);
    expect(JSON.stringify(client.getMutationCache().getAll().map((m) => m.options.mutationKey ?? null))).not.toContain(TEXT);
    await act(async () => {
      unmount();
    });
    await waitFor(() =>
      expect(
        JSON.stringify(client.getMutationCache().getAll().map((m) => [m.state.variables, m.state.data])),
      ).not.toContain(TEXT),
    );
  });
});
