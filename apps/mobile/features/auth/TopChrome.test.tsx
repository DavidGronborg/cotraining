import { render, screen } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { devSignInEnabled } from '../../lib/auth/flags';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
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
  return { Link: ({ children }: { children: string }) => <Text>{children}</Text> };
});
jest.mock('../../lib/auth/flags', () => ({ devSignInEnabled: jest.fn(() => false) }));

const devFlag = devSignInEnabled as jest.Mock;

function frameStyle() {
  return StyleSheet.flatten(screen.getByTestId('top-chrome').props.style);
}

beforeEach(() => {
  jest.clearAllMocks();
  devFlag.mockReturnValue(false);
  useSession.setState({ status: 'signed-out' });
});

describe('TopChrome (review F-M2)', () => {
  it('with the test sign-in on, the strip sits below the status bar, its colour filling the inset', async () => {
    devFlag.mockReturnValue(true);
    await render(<TopChrome />);
    expect(screen.getByText(da.devSignIn.banner)).toBeTruthy();
    expect(frameStyle()).toMatchObject({ paddingTop: TOP, backgroundColor: theme.color.ink });
  });

  it('signed in with the flag off, the account bar sits below the status bar', async () => {
    useSession.setState({ status: 'signed-in' });
    await render(<TopChrome />);
    expect(screen.getByText(da.account.profile)).toBeTruthy();
    expect(screen.queryByText(da.devSignIn.banner)).toBeNull();
    expect(frameStyle()).toMatchObject({ paddingTop: TOP, backgroundColor: theme.color.ground });
  });

  it('signed out with the flag off, the screens below still start under the inset', async () => {
    await render(<TopChrome />);
    expect(screen.queryByText(da.account.profile)).toBeNull();
    expect(frameStyle()).toMatchObject({ paddingTop: TOP });
  });
});
