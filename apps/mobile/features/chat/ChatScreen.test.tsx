// Screen 16, the pair chat (W13a, wp4b-mobile-chat). Every describe checks the state each test ends in with pass 1's
// helper (labels, roles, 44 pt, text that scales, a header). Negative controls: (a) the composer never sends an empty,
// blank or over-long text; (b) an item of an unknown kind is never drawn; (c) a 404 reads as not available and never
// names a block; (d) no message carries a Report key, and Report files a profile report; (g) a failed send keeps its
// text, Retry posts it once more, and a send that succeeded is never posted again; (h) every reaction code has its
// labelled key; (j) "Updated" is spoken after a Retry the member pressed, never on open or on pull. The sent
// announcement never speaks the message. Rework round 2 adds the mid-chat block (a 404 on a send or a reaction), the
// 409 on a reaction, a failed "Earlier messages" load, an accepted send whose read fails, and Block's Done. Every value is synthetic; no call reaches a network.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, fireEvent, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactElement, ReactNode } from 'react';
import { AccessibilityInfo, Platform, type RefreshControlProps } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import * as chat from '../../lib/api/chat';
import { ApiError } from '../../lib/api/http';
import { blockPartner, listPacts } from '../../lib/api/pact';
import * as report from '../../lib/api/report';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { checkEachTest } from '../../lib/testing/a11y';
import {
  me,
  member,
  opaque,
  PACT_ID,
  pact,
  timelineMessage,
  timelinePage,
  timelineReaction,
  twoMembers,
  USER_A,
  USER_B,
} from '../../lib/testing/fixtures';
import ChatScreen from './ChatScreen';
import { CHAT_MESSAGE_MAX_CHARS, CHAT_PAGE_LIMIT } from './rules';

jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({
  ...jest.requireActual('../../lib/api/pact'),
  listPacts: jest.fn(),
  blockPartner: jest.fn(),
}));
// Only the network calls are mocked: each answer runs through the real shape guards, as the calls do.
jest.mock('../../lib/api/chat', () => ({
  ...jest.requireActual('../../lib/api/chat'),
  getTimeline: jest.fn(),
  sendMessage: jest.fn(),
  addReaction: jest.fn(),
}));
jest.mock('../../lib/api/report', () => ({ ...jest.requireActual('../../lib/api/report'), fileReport: jest.fn() }));
const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn() };
jest.mock('expo-router', () => ({ ...jest.requireActual('expo-router'), useRouter: () => mockRouter }));

const mockedList = listPacts as jest.MockedFunction<typeof listPacts>;
const mockedBlock = blockPartner as jest.MockedFunction<typeof blockPartner>;
const mockedChat = chat as jest.Mocked<typeof chat>;
const mockedReport = report as jest.Mocked<typeof report>;
const BASE = 'http://api.synthetic.test';
const bearer = opaque('access');
const OLDER = opaque('older');
const realAuthed = useSession.getState().authed;
const PARTNER = 'user-synthetic-b';
let client: QueryClient;

const metrics = { frame: { x: 0, y: 0, width: 390, height: 844 }, insets: { top: 47, left: 0, right: 0, bottom: 34 } };
function wrapper({ children }: { children: ReactNode }) {
  return (
    <SafeAreaProvider initialMetrics={metrics}>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </SafeAreaProvider>
  );
}

const fill = (s: string, vars: Record<string, string | number>) =>
  Object.entries(vars).reduce((out, [k, v]) => out.replace(new RegExp(`\\{\\{${k}\\}\\}`, 'g'), String(v)), s);

/** The thread as the real call would answer it: through the shape guard. */
function thread(items: Parameters<typeof timelinePage>[0], older: string | null = null) {
  mockedChat.getTimeline.mockImplementation(async () => chat.asTimelinePage(timelinePage(items, { older })));
}

function withPact(o: Parameters<typeof pact>[0] = {}) {
  mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers(), ...o })]);
}

type Node = { props: Record<string, unknown>; children: (Node | string)[] | null };

/** Every word on screen: the text and the accessible names, for the "never says" checks. */
function allText(): string {
  const out: string[] = [];
  const visit = (n: Node | string) => {
    if (typeof n === 'string') return void out.push(n);
    if (typeof n.props.accessibilityLabel === 'string') out.push(n.props.accessibilityLabel);
    (n.children ?? []).forEach(visit);
  };
  const root = screen.toJSON() as Node | Node[] | null;
  (Array.isArray(root) ? root : root === null ? [] : [root]).forEach(visit);
  return out.join(' | ');
}

/** Pull to refresh: the scroll view's refresh control reports it (jest has no gesture, so its handler is called). */
async function pull() {
  const control = screen.getByTestId('chat-scroll').props.refreshControl as ReactElement<RefreshControlProps>;
  await act(async () => {
    control.props.onRefresh?.();
  });
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(bearer) });
  withPact();
  thread([]);
  mockedChat.sendMessage.mockImplementation(async (_b, _t, _p, text) => chat.asTimelineItem(timelineMessage({ actor_id: USER_A, body: text })));
  mockedChat.addReaction.mockImplementation(async () => chat.asTimelineItem(timelineReaction()));
  mockedReport.fileReport.mockResolvedValue({ id: '00000000-0000-7000-8000-0000000000f1' });
});

afterEach(() => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed });
});

describe('the chat: reading', () => {
  checkEachTest();

  it('shows one named progressbar while the thread loads', async () => {
    mockedChat.getTimeline.mockReturnValue(new Promise(() => {}));
    await render(<ChatScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('chat-loading')).toBeTruthy());
    await waitFor(() => expect(mockedChat.getTimeline).toHaveBeenCalled());
    expect(screen.getAllByRole('progressbar')).toHaveLength(1);
    expect(screen.getByRole('header', { name: da.chat.title })).toBeTruthy();
  });

  it('reads the newest page of the pact on open', async () => {
    await render(<ChatScreen />, { wrapper });
    await screen.findByTestId('chat-empty');
    expect(mockedChat.getTimeline).toHaveBeenCalledWith(BASE, bearer, PACT_ID, { before: undefined, limit: CHAT_PAGE_LIMIT });
  });

  it('with no messages yet, says something to the partner, by name', async () => {
    await render(<ChatScreen />, { wrapper });
    expect(await screen.findByText(fill(da.chat.empty, { name: PARTNER }))).toBeTruthy();
    expect(screen.getByTestId('chat-composer')).toBeTruthy();
  });

  it('shows the messages oldest first, and a removed one as removed', async () => {
    thread([
      timelineMessage({ id: 'm1', actor_id: USER_B, body: 'Run at seven?' }),
      timelineMessage({ id: 'm2', actor_id: USER_A, body: 'Yes, see you there' }),
      timelineMessage({ id: 'm3', actor_id: USER_B, body: null }),
    ]);
    await render(<ChatScreen />, { wrapper });
    await screen.findByTestId('chat-message-m1');
    const bodies = screen.getAllByTestId(/^chat-body-/).map((n) => n.props.testID);
    expect(bodies).toEqual(['chat-body-m1', 'chat-body-m2', 'chat-body-m3']);
    expect(screen.getByTestId('chat-body-m3').props.children).toBe(da.chat.removed);
    expect(screen.getByTestId('chat-body-m1').props.accessibilityLabel).toBe(fill(da.chat.bubble, { name: PARTNER, body: 'Run at seven?' }));
    expect(screen.getByTestId('chat-body-m2').props.accessibilityLabel).toBe(fill(da.chat.bubble, { name: da.chat.you, body: 'Yes, see you there' }));
    expect(screen.queryByTestId('chat-reactions-m3')).toBeNull();
  });

  it('never draws an item of a kind it does not know (negative control b)', async () => {
    thread([timelineMessage({ id: 'm1' }), timelineMessage({ id: 's1', kind: 'snap', body: 'synthetic-hidden-words' })]);
    await render(<ChatScreen />, { wrapper });
    await screen.findByTestId('chat-message-m1');
    expect(screen.queryByTestId('chat-message-s1')).toBeNull();
    expect(allText()).not.toContain('synthetic-hidden-words');
  });

  it('loads the earlier messages with the older cursor', async () => {
    thread([timelineMessage({ id: 'm2' })], OLDER);
    await render(<ChatScreen />, { wrapper });
    const earlier = await screen.findByRole('button', { name: da.chat.earlier });
    thread([timelineMessage({ id: 'm1', body: 'Earlier words' })]);
    await userEvent.setup().press(earlier);
    await screen.findByTestId('chat-message-m1');
    expect(mockedChat.getTimeline).toHaveBeenLastCalledWith(BASE, bearer, PACT_ID, { before: OLDER, limit: CHAT_PAGE_LIMIT });
    expect(screen.getAllByTestId(/^chat-body-/).map((n) => n.props.testID)).toEqual(['chat-body-m1', 'chat-body-m2']);
    expect(screen.queryByTestId('chat-earlier')).toBeNull();
  });

  it('reads the thread again on pull to refresh', async () => {
    await render(<ChatScreen />, { wrapper });
    await screen.findByTestId('chat-empty');
    const calls = mockedChat.getTimeline.mock.calls.length;
    thread([timelineMessage({ id: 'm9', body: 'New words' })]);
    await pull();
    await screen.findByTestId('chat-message-m9');
    expect(mockedChat.getTimeline.mock.calls.length).toBe(calls + 1);
  });

  it.each([
    ['offline', new ApiError('network', 'offline'), 'chat-offline', da.chat.offline],
    ['an error', new ApiError('http', 'GET answered 500', 500), 'chat-error', da.chat.loadError],
  ])('%s with nothing loaded says so, with Retry', async (_what, err, id, words) => {
    mockedChat.getTimeline.mockRejectedValue(err);
    await render(<ChatScreen />, { wrapper });
    expect(await screen.findByTestId(id)).toBeTruthy();
    expect(screen.getByText(words)).toBeTruthy();
    thread([]);
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    expect(await screen.findByTestId('chat-empty')).toBeTruthy();
  });

  it('an error over a loaded thread keeps it, with Retry', async () => {
    thread([timelineMessage({ id: 'm1' })]);
    await render(<ChatScreen />, { wrapper });
    await screen.findByTestId('chat-message-m1');
    mockedChat.getTimeline.mockRejectedValue(new ApiError('network', 'offline'));
    await pull();
    expect(await screen.findByTestId('chat-stale')).toBeTruthy();
    expect(screen.getByTestId('chat-message-m1')).toBeTruthy();
    expect(screen.getByText(da.chat.refreshError)).toBeTruthy();
  });

  it('on iOS speaks "Updated" after a Retry the member pressed, never on open or on pull (negative control j)', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const spoken = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    spoken.mockClear();
    const refreshed = () => spoken.mock.calls.filter(([m]) => m === da.a11y.refreshed).length;
    try {
      mockedChat.getTimeline.mockRejectedValue(new ApiError('network', 'offline'));
      await render(<ChatScreen />, { wrapper });
      const retry = await screen.findByRole('button', { name: da.retry });
      expect(refreshed()).toBe(0);
      thread([]);
      await userEvent.setup().press(retry);
      await screen.findByTestId('chat-empty');
      await waitFor(() => expect(refreshed()).toBe(1));
      const calls = mockedChat.getTimeline.mock.calls.length;
      await pull();
      await waitFor(() => expect(mockedChat.getTimeline.mock.calls.length).toBe(calls + 1));
      expect(refreshed()).toBe(1);
    } finally {
      // Restored whatever the assertions did, so a failure here never leaks iOS into a later test (review F-m5).
      spoken.mockRestore();
      os.restore();
    }
  });

  it('a failed "Earlier messages" load says so beside the key, keeps the thread, and the key loads it again (review F-m1)', async () => {
    thread([timelineMessage({ id: 'm2' })], OLDER);
    await render(<ChatScreen />, { wrapper });
    const earlier = await screen.findByRole('button', { name: da.chat.earlier });
    mockedChat.getTimeline.mockRejectedValue(new ApiError('network', 'offline'));
    const user = userEvent.setup();
    await user.press(earlier);
    expect(await screen.findByTestId('chat-earlier-error')).toBeTruthy();
    expect(screen.getByText(da.chat.earlierError)).toBeTruthy();
    expect(screen.queryByTestId('chat-stale')).toBeNull();
    expect(screen.queryByText(da.chat.refreshError)).toBeNull();
    expect(screen.getByTestId('chat-message-m2')).toBeTruthy();
    thread([timelineMessage({ id: 'm1', body: 'Earlier words' })]);
    await user.press(screen.getByRole('button', { name: da.chat.earlier }));
    await screen.findByTestId('chat-message-m1');
    expect(mockedChat.getTimeline).toHaveBeenLastCalledWith(BASE, bearer, PACT_ID, { before: OLDER, limit: CHAT_PAGE_LIMIT });
    expect(screen.queryByTestId('chat-earlier-error')).toBeNull();
  });
});

describe('the chat: unavailable and closed', () => {
  checkEachTest();

  it('a 404 says the chat is not available, without a composer and without naming a block (negative control c)', async () => {
    mockedChat.getTimeline.mockRejectedValue(new ApiError('not-found', 'GET answered 404', 404));
    await render(<ChatScreen />, { wrapper });
    expect(await screen.findByTestId('chat-unavailable')).toBeTruthy();
    expect(screen.getByText(da.chat.unavailable)).toBeTruthy();
    expect(screen.queryByTestId('chat-composer')).toBeNull();
    expect(screen.queryByRole('button', { name: da.block.action })).toBeNull();
    expect(allText()).not.toMatch(/blok|block/i);
  });

  it('a pact my partner has left is not available, and the thread is never asked for', async () => {
    withPact({ members: [member(), member({ user_id: USER_B, display_name: PARTNER, left_at: '2027-03-20T10:00:00Z' })] });
    await render(<ChatScreen />, { wrapper });
    expect(await screen.findByTestId('chat-unavailable')).toBeTruthy();
    expect(mockedChat.getTimeline).not.toHaveBeenCalled();
    expect(allText()).not.toMatch(/blok|block/i);
  });

  it('a completed pact reads its history, with the ended line in the composer’s place', async () => {
    withPact({ status: 'completed' });
    thread([timelineMessage({ id: 'm1' })]);
    await render(<ChatScreen />, { wrapper });
    expect(await screen.findByTestId('chat-message-m1')).toBeTruthy();
    expect(screen.getByTestId('chat-closed')).toBeTruthy();
    expect(screen.getByText(da.chat.closed)).toBeTruthy();
    expect(screen.queryByTestId('chat-composer')).toBeNull();
    expect(screen.queryByRole('button', { name: da.block.action })).toBeNull();
  });

  it('a send answered 409 chat_closed ends the composer and keeps the text with Discard only', async () => {
    mockedChat.sendMessage.mockRejectedValueOnce(new ApiError('http', 'POST answered 409', 409, 'chat_closed'));
    await render(<ChatScreen />, { wrapper });
    await fireEvent.changeText(await screen.findByTestId('chat-input'), 'Run at seven?');
    await userEvent.setup().press(screen.getByRole('button', { name: da.chat.send }));
    expect(await screen.findByTestId('chat-closed')).toBeTruthy();
    expect(screen.queryByTestId('chat-composer')).toBeNull();
    expect(screen.getByTestId('chat-failed-local-1')).toBeTruthy();
    expect(screen.queryByTestId('chat-retry-local-1')).toBeNull();
    await userEvent.setup().press(screen.getByRole('button', { name: da.chat.discard }));
    expect(screen.queryByTestId('chat-failed-local-1')).toBeNull();
  });

  it('a send answered 404, a block made mid-chat, ends the chat without naming a block, and keeps no unsent text (review F-M1, F-m2)', async () => {
    thread([timelineMessage({ id: 'm1' })]);
    mockedChat.sendMessage.mockRejectedValueOnce(new ApiError('not-found', 'POST answered 404', 404));
    await render(<ChatScreen />, { wrapper });
    await screen.findByTestId('chat-message-m1');
    await fireEvent.changeText(screen.getByTestId('chat-input'), 'synthetic-unsent-words');
    await userEvent.setup().press(screen.getByRole('button', { name: da.chat.send }));
    expect(await screen.findByTestId('chat-unavailable')).toBeTruthy();
    expect(screen.getByText(da.chat.unavailable)).toBeTruthy();
    expect(screen.queryByTestId('chat-input')).toBeNull();
    expect(screen.queryByTestId('chat-composer')).toBeNull();
    expect(screen.queryByTestId('chat-message-m1')).toBeNull();
    expect(screen.queryByRole('button', { name: da.block.action })).toBeNull();
    expect(allText()).not.toMatch(/blok|block/i);
    expect(allText()).not.toContain('synthetic-unsent-words');
  });

  it('a reaction answered 409 chat_closed ends the composer and keeps the thread readable (review F-M2)', async () => {
    thread([timelineMessage({ id: 'm1' })]);
    mockedChat.addReaction.mockRejectedValueOnce(new ApiError('http', 'POST answered 409', 409, 'chat_closed'));
    await render(<ChatScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByTestId('chat-react-m1-clap'));
    expect(await screen.findByTestId('chat-closed')).toBeTruthy();
    expect(screen.getByText(da.chat.closed)).toBeTruthy();
    expect(screen.getByTestId('chat-message-m1')).toBeTruthy();
    expect(screen.queryByTestId('chat-composer')).toBeNull();
    expect(screen.queryByText(da.chat.reactError)).toBeNull();
  });

  it('a reaction answered 404 says the chat is not available, without naming a block (review F-M2)', async () => {
    thread([timelineMessage({ id: 'm1' })]);
    mockedChat.addReaction.mockRejectedValueOnce(new ApiError('not-found', 'POST answered 404', 404));
    await render(<ChatScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByTestId('chat-react-m1-clap'));
    expect(await screen.findByTestId('chat-unavailable')).toBeTruthy();
    expect(screen.queryByTestId('chat-message-m1')).toBeNull();
    expect(screen.queryByTestId('chat-composer')).toBeNull();
    expect(screen.queryByText(da.chat.reactError)).toBeNull();
    expect(allText()).not.toMatch(/blok|block/i);
  });
});

describe('the chat: sending', () => {
  checkEachTest();

  it.each([
    ['empty', ''],
    ['blank', '   \n '],
    ['one over the limit', 'x'.repeat(CHAT_MESSAGE_MAX_CHARS + 1)],
  ])('never sends an %s text (negative control a)', async (_what, raw) => {
    await render(<ChatScreen />, { wrapper });
    await fireEvent.changeText(await screen.findByTestId('chat-input'), raw);
    const send = screen.getByRole('button', { name: da.chat.send });
    expect(send.props.accessibilityState).toMatchObject({ disabled: true });
    await userEvent.setup().press(send);
    expect(mockedChat.sendMessage).not.toHaveBeenCalled();
  });

  it('says how many characters are left, and when the text is too long', async () => {
    await render(<ChatScreen />, { wrapper });
    await fireEvent.changeText(await screen.findByTestId('chat-input'), 'abc');
    expect(screen.getByText(fill(da.chat.charsLeft_other, { count: CHAT_MESSAGE_MAX_CHARS - 3 }))).toBeTruthy();
    await fireEvent.changeText(screen.getByTestId('chat-input'), 'x'.repeat(CHAT_MESSAGE_MAX_CHARS + 1));
    expect(screen.getByText(fill(da.chat.tooLong, { max: CHAT_MESSAGE_MAX_CHARS }))).toBeTruthy();
  });

  it('sends a text at the limit, trimmed, clears the field and reads the thread again', async () => {
    const text = 'x'.repeat(CHAT_MESSAGE_MAX_CHARS);
    await render(<ChatScreen />, { wrapper });
    await fireEvent.changeText(await screen.findByTestId('chat-input'), `  ${text}  `);
    const calls = mockedChat.getTimeline.mock.calls.length;
    thread([timelineMessage({ id: 'mine', actor_id: USER_A, body: text })]);
    await userEvent.setup().press(screen.getByRole('button', { name: da.chat.send }));
    expect(mockedChat.sendMessage).toHaveBeenCalledWith(BASE, bearer, PACT_ID, text);
    expect(await screen.findByTestId('chat-message-mine')).toBeTruthy();
    expect(mockedChat.getTimeline.mock.calls.length).toBe(calls + 1);
    expect(screen.getByTestId('chat-input').props.value).toBe('');
    expect(screen.queryByTestId(/^chat-(sending|failed)-/)).toBeNull();
  });

  it('a refused send keeps its text with Not sent; Retry posts it once more, and a success is never posted again (negative control g)', async () => {
    mockedChat.sendMessage.mockRejectedValueOnce(new ApiError('http', 'POST answered 500', 500));
    await render(<ChatScreen />, { wrapper });
    await fireEvent.changeText(await screen.findByTestId('chat-input'), 'Run at seven?');
    const user = userEvent.setup();
    await user.press(screen.getByRole('button', { name: da.chat.send }));
    expect(await screen.findByTestId('chat-failed-local-1')).toBeTruthy();
    expect(screen.getByText(da.chat.notSent)).toBeTruthy();
    expect(screen.getByTestId('chat-pending-body-local-1').props.children).toBe('Run at seven?');
    expect(mockedChat.sendMessage).toHaveBeenCalledTimes(1);

    await user.press(screen.getByTestId('chat-retry-local-1'));
    await waitFor(() => expect(screen.queryByTestId('chat-failed-local-1')).toBeNull());
    expect(screen.queryByTestId('chat-sending-local-1')).toBeNull();
    expect(mockedChat.sendMessage).toHaveBeenCalledTimes(2);
    expect(mockedChat.sendMessage).toHaveBeenLastCalledWith(BASE, bearer, PACT_ID, 'Run at seven?');
    await pull();
    expect(mockedChat.sendMessage).toHaveBeenCalledTimes(2);
  });

  it('on iOS says "Sent" after a send, and never speaks the message', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const spoken = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    spoken.mockClear();
    await render(<ChatScreen />, { wrapper });
    await fireEvent.changeText(await screen.findByTestId('chat-input'), 'synthetic-private-words');
    await userEvent.setup().press(screen.getByRole('button', { name: da.chat.send }));
    try {
      await waitFor(() => expect(spoken).toHaveBeenCalledWith(da.chat.sent));
      expect(spoken.mock.calls.some(([m]) => String(m).includes('synthetic-private-words'))).toBe(false);
    } finally {
      spoken.mockRestore();
      os.restore();
    }
  });

  it('a send the API accepted stays on screen when the read after it fails (review F-m7)', async () => {
    mockedChat.sendMessage.mockImplementationOnce(async (_b, _t, _p, text) =>
      chat.asTimelineItem(timelineMessage({ id: 'sent1', actor_id: USER_A, body: text })),
    );
    await render(<ChatScreen />, { wrapper });
    await fireEvent.changeText(await screen.findByTestId('chat-input'), 'Run at seven?');
    mockedChat.getTimeline.mockRejectedValue(new ApiError('network', 'offline'));
    await userEvent.setup().press(screen.getByRole('button', { name: da.chat.send }));
    expect(await screen.findByTestId('chat-message-sent1')).toBeTruthy();
    expect(screen.getByTestId('chat-body-sent1').props.accessibilityLabel).toBe(fill(da.chat.bubble, { name: da.chat.you, body: 'Run at seven?' }));
    expect(await screen.findByTestId('chat-stale')).toBeTruthy();
    expect(screen.queryByTestId(/^chat-(sending|failed)-/)).toBeNull();
    expect(screen.queryByTestId('chat-empty')).toBeNull();
    // A read that holds the message draws it once, where the thread puts it.
    thread([timelineMessage({ id: 'm0' }), timelineMessage({ id: 'sent1', actor_id: USER_A, body: 'Run at seven?' })]);
    await pull();
    await waitFor(() => expect(screen.queryByTestId('chat-stale')).toBeNull());
    expect(screen.getAllByTestId(/^chat-body-/).map((n) => n.props.testID)).toEqual(['chat-body-m0', 'chat-body-sent1']);
  });
});

describe('the chat: reactions', () => {
  checkEachTest();

  it('offers every reaction code as a labelled key, mine checked and disabled; an unchecked key reacts (negative control h)', async () => {
    const m = timelineMessage({ id: 'm1', actor_id: USER_B });
    thread([m, timelineReaction({ id: 'r1', ref_id: 'm1', actor_id: USER_A, reaction: 'heart' }), timelineReaction({ id: 'r2', ref_id: 'm1', actor_id: USER_B, reaction: 'heart' })]);
    await render(<ChatScreen />, { wrapper });
    await screen.findByTestId('chat-message-m1');
    for (const code of chat.REACTION_CODES) {
      const key = screen.getByTestId(`chat-react-m1-${code}`);
      const count = code === 'heart' ? 2 : 0;
      expect(key.props.accessibilityRole).toBe('button');
      expect(key.props.accessibilityLabel).toBe(fill(da.chat.reactionKey, { reaction: da.chat.reaction[code], name: PARTNER, count }));
      expect(key.props.accessibilityState).toMatchObject({ checked: code === 'heart', disabled: code === 'heart' });
    }
    expect(screen.queryByTestId('chat-message-r1')).toBeNull();
    const user = userEvent.setup();
    await user.press(screen.getByTestId('chat-react-m1-heart'));
    expect(mockedChat.addReaction).not.toHaveBeenCalled();
    await user.press(screen.getByTestId('chat-react-m1-strong'));
    await waitFor(() => expect(mockedChat.addReaction).toHaveBeenCalledWith(BASE, bearer, 'm1', 'strong'));
  });

  it('a refused reaction says so', async () => {
    thread([timelineMessage({ id: 'm1' })]);
    mockedChat.addReaction.mockRejectedValueOnce(new ApiError('http', 'POST answered 500', 500));
    await render(<ChatScreen />, { wrapper });
    await userEvent.setup().press(await screen.findByTestId('chat-react-m1-clap'));
    expect(await screen.findByText(da.chat.reactError)).toBeTruthy();
  });
});

describe('the chat: report and block', () => {
  checkEachTest();

  it('has no Report key on a message, and Report files a profile report about the partner (negative control d)', async () => {
    thread([timelineMessage({ id: 'm1' }), timelineMessage({ id: 'm2', actor_id: USER_A })]);
    await render(<ChatScreen />, { wrapper });
    await screen.findByTestId('chat-message-m1');
    expect(screen.queryByTestId(/chat-message-report/)).toBeNull();
    expect(screen.getAllByRole('button', { name: da.report.action })).toHaveLength(1);
    expect(screen.getByRole('header', { name: fill(da.chat.safetyHeading, { name: PARTNER }) })).toBeTruthy();
    const user = userEvent.setup();
    await user.press(screen.getByTestId('report-open'));
    await user.press(screen.getByTestId('report-reason-harassment'));
    await user.press(screen.getByTestId('report-confirm'));
    await waitFor(() =>
      expect(mockedReport.fileReport).toHaveBeenCalledWith(BASE, bearer, { target_kind: 'profile', target_id: USER_B, reason: 'harassment' }),
    );
  });

  it('offers Block while the pact can still end', async () => {
    await render(<ChatScreen />, { wrapper });
    await screen.findByTestId('chat-empty');
    expect(screen.getByRole('button', { name: da.block.action })).toBeTruthy();
  });

  it("Block's Done reads the pacts list again and leaves the chat for Today (review F-m6)", async () => {
    mockedBlock.mockResolvedValue(undefined);
    await render(<ChatScreen />, { wrapper });
    await screen.findByTestId('chat-empty');
    const user = userEvent.setup();
    await user.press(screen.getByTestId('block-open'));
    await user.press(screen.getByTestId('block-confirm'));
    expect(await screen.findByTestId('block-done')).toBeTruthy();
    expect(mockedBlock).toHaveBeenCalledWith(BASE, bearer, PACT_ID);
    expect(mockRouter.replace).not.toHaveBeenCalled();
    const reads = mockedList.mock.calls.length;
    await user.press(screen.getByTestId('block-finish'));
    expect(mockRouter.replace).toHaveBeenCalledWith('/');
    await waitFor(() => expect(mockedList.mock.calls.length).toBeGreaterThan(reads));
  });
});
