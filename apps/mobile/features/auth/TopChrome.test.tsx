import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { StyleSheet } from 'react-native';

import { PILL_CLEARANCE } from '../../components/metrics';
import { devSignInEnabled } from '../../lib/auth/flags';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { useLiveStore } from '../../lib/live/live-store';
import { checkEachTest, expectAccessibleControls, expectTextScales } from '../../lib/testing/a11y';
import { opaque } from '../../lib/testing/fixtures';
import { theme } from '../../lib/theme';
import TopChrome from './TopChrome';

// A Dynamic Island iPhone's top inset; the frame must take it, or the strip's text sits under the island.
const TOP = 59;

jest.mock('react-native-safe-area-context', () => ({
  useSafeAreaInsets: jest.fn(() => ({ top: 59, right: 0, bottom: 34, left: 0 })),
}));
jest.mock('expo-router', () => {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const { Text } = require('react-native');
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const { cloneElement } = require('react');
  // `asChild` hands the link's href and press to its child (the shared TextLink's Pressable), as the real Link does.
  return {
    Link: ({ children, href, asChild }: { children: never; href: string; asChild?: boolean }) =>
      asChild ? cloneElement(children, { href, onPress: () => {} }) : <Text>{children}</Text>,
  };
});
jest.mock('../../lib/auth/flags', () => ({ devSignInEnabled: jest.fn(() => false) }));
// The account bar reads the pacts query for its Pact link (W6): a provider, and a list that stays loading (no
// pact, and no state update after the frame is measured).
jest.mock('../../lib/api/pact', () => ({
  ...jest.requireActual('../../lib/api/pact'),
  listPacts: jest.fn(() => new Promise(() => {})),
}));

let client: QueryClient;
const realAuthed = useSession.getState().authed;
function wrapper({ children }: { children: ReactNode }) {
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

const devFlag = devSignInEnabled as jest.Mock;

function frameStyle() {
  return StyleSheet.flatten(screen.getByTestId('top-chrome').props.style);
}

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: Infinity } } });
  devFlag.mockReturnValue(false);
  // A stand-in bearer: with no stored pair the real `authed` would end the session the test sets up.
  useSession.setState({ status: 'signed-out', authed: async (call) => call(opaque('access')) });
});

afterEach(() => {
  client.clear();
  useSession.setState({ authed: realAuthed });
});

describe('TopChrome (review F-M2)', () => {
  checkEachTest({ header: false });
  it('with the test sign-in on, the strip sits below the status bar, its colour filling the inset', async () => {
    devFlag.mockReturnValue(true);
    await render(<TopChrome />, { wrapper });
    expect(screen.getByText(da.devSignIn.banner)).toBeTruthy();
    expectAccessibleControls();
    expectTextScales();
    expect(frameStyle()).toMatchObject({ paddingTop: TOP, backgroundColor: theme.color.ink });
  });

  it('signed in with the flag off, the account bar sits below the status bar', async () => {
    useSession.setState({ status: 'signed-in' });
    await render(<TopChrome />, { wrapper });
    expect(screen.getByText(da.account.profile)).toBeTruthy();
    expect(screen.getByRole('link', { name: da.account.settings })).toBeTruthy();
    expectAccessibleControls();
    expectTextScales();

    expect(screen.queryByText(da.devSignIn.banner)).toBeNull();
    expect(frameStyle()).toMatchObject({ paddingTop: TOP, backgroundColor: theme.color.ground });
  });

  it('signed out with the flag off, the screens below still start under the inset', async () => {
    await render(<TopChrome />, { wrapper });
    expect(screen.queryByText(da.account.profile)).toBeNull();
    expect(frameStyle()).toMatchObject({ paddingTop: TOP });
  });
});

describe('TopChrome with the camera-live pill (AC-4.11: never covered)', () => {
  checkEachTest({ header: false });
  afterEach(() => useLiveStore.getState().endLive());

  it.each([true, false])('while a session is live, starts the strip and the bar below the pill (flag %p)', async (flag) => {
    devFlag.mockReturnValue(flag);
    useSession.setState({ status: 'signed-in' });
    useLiveStore.getState().startLive();
    await render(<TopChrome />, { wrapper });
    expect(frameStyle()).toMatchObject({ paddingTop: TOP + PILL_CLEARANCE });
  });

  it('idle, takes the inset only', async () => {
    useSession.setState({ status: 'signed-in' });
    await render(<TopChrome />, { wrapper });
    expect(frameStyle()).toMatchObject({ paddingTop: TOP });
  });
});
