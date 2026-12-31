import { render, screen, userEvent } from '@testing-library/react-native';
import { router } from 'expo-router';

import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { checkEachTest, expectAccessibleScreen } from '../../lib/testing/a11y';
import MagicLinkRequestScreen from './MagicLinkRequestScreen';

jest.mock('expo-router', () => ({ router: { canGoBack: () => false, back: jest.fn(), replace: jest.fn() } }));

const requestMagicLink = jest.fn();
const TESTER = 'tester@example.test';

beforeEach(() => {
  jest.clearAllMocks();
  useSession.setState({ status: 'signed-out', requestMagicLink });
});

async function send(email: string) {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText(da.auth.magicLink.email), email);
  await user.press(screen.getByRole('button', { name: da.auth.magicLink.send }));
}

describe('MagicLinkRequestScreen (W14d)', () => {
  checkEachTest();

  it('sends the address and then says to check the mail', async () => {
    requestMagicLink.mockResolvedValue({ ok: true });
    await render(<MagicLinkRequestScreen />);
    expectAccessibleScreen();
    await send(TESTER);
    expect(requestMagicLink).toHaveBeenCalledWith(TESTER);
    expect(await screen.findByText(da.auth.magicLink.sent)).toBeTruthy();
    expect(screen.queryByLabelText(da.auth.magicLink.email)).toBeNull();
  });

  it('refuses something that is not an address without calling the API', async () => {
    await render(<MagicLinkRequestScreen />);
    await send('not-an-address');
    expect(requestMagicLink).not.toHaveBeenCalled();
    expect(await screen.findByText(da.auth.magicLink.invalidEmail)).toBeTruthy();
  });

  it('says the service is not ready on a 503', async () => {
    requestMagicLink.mockResolvedValue({ ok: false, kind: 'unavailable' });
    await render(<MagicLinkRequestScreen />);
    await send(TESTER);
    expect(await screen.findByText(da.auth.error.unavailable)).toBeTruthy();
    expect(screen.queryByText(da.auth.magicLink.sent)).toBeNull();
  });

  it('says the server cannot be reached on a network failure', async () => {
    requestMagicLink.mockResolvedValue({ ok: false, kind: 'network' });
    await render(<MagicLinkRequestScreen />);
    await send(TESTER);
    expect(await screen.findByText(da.auth.error.network)).toBeTruthy();
  });

  // Review F-m8: any other answer falls back to the generic failure, with the email provider named.
  it('says the sign-in failed on any other answer', async () => {
    requestMagicLink.mockResolvedValue({ ok: false, kind: 'unauthorized' });
    await render(<MagicLinkRequestScreen />);
    await send(TESTER);
    const failed = da.auth.error.failed.replace('{{provider}}', da.auth.provider.email);
    expect(await screen.findByText(failed)).toBeTruthy();
    expect(screen.queryByText(da.auth.magicLink.sent)).toBeNull();
  });

  it('goes back to screen 1', async () => {
    await render(<MagicLinkRequestScreen />);
    await userEvent.setup().press(screen.getByRole('button', { name: da.auth.magicLink.back }));
    expect(router.replace).toHaveBeenCalledWith('/welcome');
  });
});
