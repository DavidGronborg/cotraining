// Screen 20, the week recap. Negative control 2 lives here: an open week (`planning`, `locked`) shows the not-closed
// line, renders no recap content and never asks for the recap; a closed week (`succeeded`, `failed`) asks once and
// shows sessions, streak change, XP and forfeit. A parameter that is not a Monday date makes neither call. No best-snap
// block and no image ship before the camera loop (D6). Since wp8-a11y-pass-2 the helper checks each test's end state,
// each member's figures and the streak change are asserted as one described element (the task's negative control 2: a
// recap status without its description fails here), and a Retry that brings the recap back is spoken once on iOS.
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Platform, Share } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { ApiError } from '../../lib/api/http';
import { listPacts } from '../../lib/api/pact';
import * as planning from '../../lib/api/planning';
import * as stats from '../../lib/api/stats';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { forfeit, me, opaque, PACT_ID, pact, twoMembers, USER_A, week, weekRecap } from '../../lib/testing/fixtures';
import RecapScreen from './RecapScreen';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => false) };
let mockParams: { week?: string } = {};
jest.mock('expo-router', () => ({ useRouter: () => mockRouter, useLocalSearchParams: () => mockParams }));
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/pact', () => ({ ...jest.requireActual('../../lib/api/pact'), listPacts: jest.fn() }));
jest.mock('../../lib/api/planning', () => ({ ...jest.requireActual('../../lib/api/planning'), getWeek: jest.fn() }));
jest.mock('../../lib/api/stats', () => ({ ...jest.requireActual('../../lib/api/stats'), getWeekRecap: jest.fn() }));

const mockedList = listPacts as jest.MockedFunction<typeof listPacts>;
const mockedPlanning = planning as jest.Mocked<typeof planning>;
const mockedStats = stats as jest.Mocked<typeof stats>;
const WEEK = '2027-03-15';
const BASE = 'http://api.synthetic.test';
const bearer = opaque('access');
const realAuthed = useSession.getState().authed;
let client: QueryClient;

const metrics = { frame: { x: 0, y: 0, width: 390, height: 844 }, insets: { top: 47, left: 0, right: 0, bottom: 34 } };
function wrapper({ children }: { children: ReactNode }) {
  return (
    <SafeAreaProvider initialMetrics={metrics}>
      <QueryClientProvider client={client}>{children}</QueryClientProvider>
    </SafeAreaProvider>
  );
}

/** The host element types in the rendered tree (an Image would be a snap or a placeholder picture). */
function hostTypes(): string[] {
  const out: string[] = [];
  const walk = (node: unknown): void => {
    if (Array.isArray(node)) return node.forEach(walk);
    if (node && typeof node === 'object' && 'type' in node) {
      out.push(String((node as { type: unknown }).type));
      walk((node as { children?: unknown }).children);
    }
  };
  walk(screen.toJSON());
  return out;
}

type HostJson = { type: string; props: Record<string, unknown>; children: (HostJson | string)[] | null };

/** The host children of the rendered element with this testID, in render (reading) order. */
function hostChildren(testID: string): HostJson[] {
  let found: HostJson | undefined;
  const walk = (node: unknown): void => {
    if (Array.isArray(node)) return node.forEach(walk);
    if (found || !node || typeof node !== 'object' || !('props' in node)) return;
    const n = node as HostJson;
    if (n.props.testID === testID) found = n;
    else walk(n.children);
  };
  walk(screen.toJSON());
  return (found?.children ?? []).filter((c): c is HostJson => typeof c === 'object');
}

const CONTENT = ['recap', 'recap-sessions', 'recap-streak', 'recap-xp', 'recap-forfeits'];

beforeEach(() => {
  jest.clearAllMocks();
  mockParams = { week: WEEK };
  client = new QueryClient({ defaultOptions: { queries: { retry: false, retryDelay: 0, gcTime: Infinity } } });
  useSession.setState({ status: 'signed-in', me: me(), authed: async (call) => call(bearer) });
  mockedList.mockResolvedValue([pact({ status: 'active', members: twoMembers() })]);
  mockedStats.getWeekRecap.mockResolvedValue(weekRecap());
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, authed: realAuthed });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('an open week is not reachable (negative control 2)', () => {
  checkEachTest();
  it.each(['planning', 'locked'])('a %s week says it is not over and never asks for the recap', async (status) => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status }));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-not-closed')).toBeTruthy();
    expect(screen.getByText(da.recap.notClosed)).toBeTruthy();
    expect(mockedPlanning.getWeek).toHaveBeenCalledWith(BASE, bearer, PACT_ID, WEEK);
    expect(mockedStats.getWeekRecap).not.toHaveBeenCalled();
    for (const id of CONTENT) expect(screen.queryByTestId(id)).toBeNull();
  });

  it('a parameter that is not a Monday date makes no call', async () => {
    mockParams = { week: 'synthetic-1' };
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-not-found')).toBeTruthy();
    expect(mockedPlanning.getWeek).not.toHaveBeenCalled();
    expect(mockedStats.getWeekRecap).not.toHaveBeenCalled();
  });
});

describe('a closed week shows its recap', () => {
  checkEachTest();
  it('succeeded: a week met through a rescue reads met, the streak reached, XP and no forfeit', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap')).toBeTruthy();
    expect(mockedStats.getWeekRecap).toHaveBeenCalledTimes(1);
    expect(mockedStats.getWeekRecap).toHaveBeenCalledWith(BASE, bearer, PACT_ID, WEEK);
    // Member A: 2 verified plus 1 rescued of 3 is met, as week close counts it; the rescued line is the breakdown.
    expect(screen.getByText('3 af 3 godkendt')).toBeTruthy();
    expect(screen.getByText('2 af 2 godkendt')).toBeTruthy();
    expect(screen.getByText('1 reddet')).toBeTruthy();
    expect(screen.getByText('Båndet nåede 3 uger.')).toBeTruthy();
    expect(screen.getByTestId('streak-visual-building')).toBeTruthy();
    expect(screen.getByText('60 XP i denne uge')).toBeTruthy();
    expect(screen.getByText(da.recap.noForfeit)).toBeTruthy();
    // Me first, by my name; then my partner.
    expect(screen.getByTestId('recap-member-me')).toBeTruthy();
    expect(screen.getByText('user-synthetic-a')).toBeTruthy();
    expect(screen.getByText('user-synthetic-b')).toBeTruthy();
  });

  it('reads each member and the streak change as one element with its words (wp8-a11y-pass-2)', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    await render(<RecapScreen />, { wrapper });
    await screen.findByTestId('recap');
    const described = (testID: string) => {
      const n = screen.getByTestId(testID);
      expect(n.props.accessible).toBe(true);
      expect(n.props.accessibilityRole).toBe('text');
      return n.props.accessibilityLabel;
    };
    expect(described('recap-member-me')).toBe('user-synthetic-a, 3 af 3 godkendt, 0 misset, 1 reddet');
    expect(described('recap-member-partner')).toBe('user-synthetic-b, 2 af 2 godkendt, 0 misset');
    expect(described('recap-streak-change')).toBe('Båndet holder, 3 uger, Båndet nåede 3 uger.');
    // Reading order is render order: the streak header, then the one element it titles.
    expect(hostChildren('recap-streak').map((c) => c.props.testID ?? c.props.accessibilityRole)).toEqual([
      'header',
      'recap-streak-change',
    ]);
  });

  it('a streak that ended reads as one element, neutrally (wp8-a11y-pass-2)', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'failed' }));
    mockedStats.getWeekRecap.mockResolvedValue(weekRecap({ status: 'failed', streak: 0 }));
    await render(<RecapScreen />, { wrapper });
    await screen.findByTestId('recap');
    expect(screen.getByTestId('recap-streak-change').props.accessibilityLabel).toBe(`Ingens skyld, 0 uger, ${da.recap.ended}`);
  });

  it('failed: the streak ended neutrally, and the forfeit plainly with no amount', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'failed' }));
    mockedStats.getWeekRecap.mockResolvedValue(
      weekRecap({
        status: 'failed',
        streak: 0,
        members: [{ user_id: USER_A, target: 3, verified: 1, missed: 2, reliability: 50 }],
        forfeits: [forfeit({ user_id: USER_A })],
      }),
    );
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap')).toBeTruthy();
    expect(mockedStats.getWeekRecap).toHaveBeenCalledTimes(1);
    expect(screen.getByText(da.recap.ended)).toBeTruthy();
    expect(screen.getByTestId('streak-visual-lost')).toBeTruthy();
    expect(screen.getByText('2 misset')).toBeTruthy();
    expect(screen.getByText('Du skylder: synthetic-forfeit: one coffee')).toBeTruthy();
    expect(screen.queryByText(/kr|€|\$|DKK/)).toBeNull();
  });

  it('says it in English too', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByText(en.recap.noForfeit)).toBeTruthy();
    expect(screen.getByText('The streak reached 3 weeks.')).toBeTruthy();
    expect(screen.getByText('3 of 3 approved')).toBeTruthy();
    expect(screen.getByText('1 rescued')).toBeTruthy();
  });

  it('draws no best-snap block and no image (D6)', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    await render(<RecapScreen />, { wrapper });
    await screen.findByTestId('recap');
    expect(screen.queryByTestId(/snap/)).toBeNull();
    expect(hostTypes()).not.toContain('Image');
  });
});

describe('the recap states', () => {
  checkEachTest();
  it('a skeleton while the week loads', async () => {
    mockedPlanning.getWeek.mockReturnValue(new Promise(() => {}));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-loading')).toBeTruthy();
    expect(screen.getByLabelText(da.loading)).toBeTruthy();
  });

  it('a skeleton while the recap loads', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    mockedStats.getWeekRecap.mockReturnValue(new Promise(() => {}));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-loading')).toBeTruthy();
  });

  it('a week outside the pact is not found, with a key to Today', async () => {
    mockedPlanning.getWeek.mockRejectedValue(new ApiError('not-found', 'outside', 404));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-not-found')).toBeTruthy();
    await userEvent.setup().press(screen.getByRole('button', { name: da.verify.backToday }));
    expect(mockRouter.replace).toHaveBeenCalledWith('/');
    expect(mockedStats.getWeekRecap).not.toHaveBeenCalled();
  });

  it('an error says so with Retry, and Retry reads the recap again', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    mockedStats.getWeekRecap.mockRejectedValueOnce(new ApiError('shape', 'x'));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-error')).toBeTruthy();
    expect(screen.getByText(da.recap.loadError)).toBeTruthy();
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    expect(await screen.findByTestId('recap')).toBeTruthy();
    expect(mockedStats.getWeekRecap).toHaveBeenCalledTimes(2);
  });

  it('on iOS, a Retry that brings the recap back speaks the refreshed line once, and nothing on mount (wp8-a11y-pass-2)', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    mockedStats.getWeekRecap.mockRejectedValueOnce(new ApiError('shape', 'x'));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-error')).toBeTruthy();
    expect(announce).not.toHaveBeenCalledWith(da.a11y.refreshed);
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    expect(await screen.findByTestId('recap')).toBeTruthy();
    await waitFor(() => expect(announce.mock.calls.filter(([m]) => m === da.a11y.refreshed)).toHaveLength(1));
    announce.mockRestore();
    os.restore();
  });

  it('on iOS, a loaded recap says no refreshed line', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear();
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap')).toBeTruthy();
    expect(announce).not.toHaveBeenCalled();
    announce.mockRestore();
    os.restore();
  });

  it('offline says so', async () => {
    mockedPlanning.getWeek.mockRejectedValue(new ApiError('network', 'offline'));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-offline', {}, { timeout: 5000 })).toBeTruthy();
    expect(screen.getByText(da.recap.offline)).toBeTruthy();
  });
});

// W12b wp6-mobile-recap: a loaded closed recap is shared as text through the share sheet (react-native `Share`), with
// the date, both members' sessions, the streak change and XP; never the forfeit text and never a snap (D6, E6-5).
describe('share the recap as text (W12b wp6-mobile-recap)', () => {
  checkEachTest();
  let shareSpy: jest.SpyInstance;
  beforeEach(() => {
    shareSpy = jest.spyOn(Share, 'share').mockResolvedValue({ action: 'sharedAction', activityType: undefined });
  });
  afterEach(() => {
    shareSpy.mockRestore();
  });

  const dateIn = (language: string) =>
    new Date(`${WEEK}T12:00:00Z`).toLocaleDateString(language, { day: 'numeric', month: 'long', timeZone: 'UTC' });
  const sharedMessage = (): string => {
    expect(shareSpy).toHaveBeenCalledTimes(1);
    return (shareSpy.mock.calls[0][0] as { message: string }).message;
  };
  const english = async () => {
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
  };

  it('a succeeded week shares the date, both members, the streak reached and XP', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    await english();
    await render(<RecapScreen />, { wrapper });
    await screen.findByTestId('recap');
    await userEvent.setup().press(screen.getByRole('button', { name: en.recap.share }));
    expect(sharedMessage()).toBe(
      [
        `CoTraining, week of ${dateIn('en')}`,
        'user-synthetic-a: 3 of 3 approved',
        'user-synthetic-b: 2 of 2 approved',
        'The streak reached 3 weeks.',
        '60 XP this week',
      ].join('\n'),
    );
  });

  it('a failed week shares that the streak ended, neutrally', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'failed' }));
    mockedStats.getWeekRecap.mockResolvedValue(weekRecap({ status: 'failed', streak: 0 }));
    await english();
    await render(<RecapScreen />, { wrapper });
    await screen.findByTestId('recap');
    await userEvent.setup().press(screen.getByTestId('recap-share'));
    expect(sharedMessage()).toContain(en.recap.ended);
  });

  it('negative control: the forfeit text shows on screen but never leaves the app in the share', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'failed' }));
    mockedStats.getWeekRecap.mockResolvedValue(
      weekRecap({ status: 'failed', streak: 0, forfeits: [forfeit({ user_id: USER_A })] }),
    );
    await render(<RecapScreen />, { wrapper });
    await screen.findByTestId('recap');
    expect(screen.getByText('Du skylder: synthetic-forfeit: one coffee')).toBeTruthy();
    await userEvent.setup().press(screen.getByTestId('recap-share'));
    const message = sharedMessage();
    expect(message).not.toContain('synthetic-forfeit');
    expect(message).not.toContain(da.recap.forfeits);
  });

  it('negative control: an open week has no share key and shares nothing', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'locked' }));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-not-closed')).toBeTruthy();
    expect(screen.queryByTestId('recap-share')).toBeNull();
    expect(shareSpy).not.toHaveBeenCalled();
  });

  it('an error has no share key', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    mockedStats.getWeekRecap.mockRejectedValueOnce(new ApiError('shape', 'x'));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-error')).toBeTruthy();
    expect(screen.queryByTestId('recap-share')).toBeNull();
    expect(shareSpy).not.toHaveBeenCalled();
  });

  it('a week outside the pact has no share key', async () => {
    mockedPlanning.getWeek.mockRejectedValueOnce(new ApiError('not-found', 'outside', 404));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-not-found')).toBeTruthy();
    expect(screen.queryByTestId('recap-share')).toBeNull();
    expect(shareSpy).not.toHaveBeenCalled();
  });

  it('says it in Danish', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    await render(<RecapScreen />, { wrapper });
    await screen.findByTestId('recap');
    await userEvent.setup().press(screen.getByRole('button', { name: da.recap.share }));
    const message = sharedMessage();
    expect(message.startsWith(`CoTraining, ugen fra ${dateIn('da')}\n`)).toBe(true);
    expect(message).toContain('user-synthetic-a: 3 af 3 godkendt');
    expect(message).toContain('Båndet nåede 3 uger.');
    expect(message).toContain('60 XP i denne uge');
  });

  it('the share key draws no image (D6)', async () => {
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    await render(<RecapScreen />, { wrapper });
    expect(await screen.findByTestId('recap-share')).toBeTruthy();
    expect(hostTypes()).not.toContain('Image');
    expect(screen.queryByTestId(/snap/)).toBeNull();
  });

  it('a share sheet that rejects leaves the recap on screen', async () => {
    shareSpy.mockRejectedValueOnce(new Error('dismissed'));
    mockedPlanning.getWeek.mockResolvedValue(week({ week_start: WEEK, status: 'succeeded' }));
    await render(<RecapScreen />, { wrapper });
    await screen.findByTestId('recap');
    await userEvent.setup().press(screen.getByTestId('recap-share'));
    expect(shareSpy).toHaveBeenCalledTimes(1);
    expect(screen.getByTestId('recap')).toBeTruthy();
    expect(screen.getByTestId('recap-share')).toBeTruthy();
  });
});
