import { act, render, screen, userEvent } from '@testing-library/react-native';
import { router } from 'expo-router';

import { usePendingMagicLink } from '../../lib/auth/pending-magic-link';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { checkEachTest, expectAccessibleScreen } from '../../lib/testing/a11y';
import { opaque } from '../../lib/testing/fixtures';
import MagicLinkOpenScreen from './MagicLinkOpenScreen';

jest.mock('expo-router', () => ({ router: { replace: jest.fn() } }));

const signInWithMagicLink = jest.fn();
const token = opaque('link');

beforeEach(() => {
  jest.clearAllMocks();
  usePendingMagicLink.getState().clear();
  useSession.setState({ status: 'signed-out', signInWithMagicLink });
});

describe('MagicLinkOpenScreen (W14d)', () => {
  checkEachTest();

  it('takes the held token once and signs in with it', async () => {
    signInWithMagicLink.mockReturnValue(new Promise(() => {}));
    usePendingMagicLink.getState().hold(token);
    await render(<MagicLinkOpenScreen />);
    expect(screen.getByText(da.auth.magicLink.opening)).toBeTruthy();
    expect(signInWithMagicLink).toHaveBeenCalledTimes(1);
    expect(signInWithMagicLink).toHaveBeenCalledWith(token);
    expect(usePendingMagicLink.getState().token).toBeNull();
    expect(screen.queryByText(token)).toBeNull();
    expectAccessibleScreen();
  });

  it('without a held token says to ask for a new link, and goes back', async () => {
    await render(<MagicLinkOpenScreen />);
    expect(await screen.findByText(da.auth.magicLink.invalid)).toBeTruthy();
    expect(signInWithMagicLink).not.toHaveBeenCalled();
    await userEvent.setup().press(screen.getByRole('button', { name: da.auth.magicLink.back }));
    expect(router.replace).toHaveBeenCalledWith('/welcome');
  });

  it('a used or expired link says to ask for a new one', async () => {
    signInWithMagicLink.mockResolvedValue({ ok: false, kind: 'unauthorized' });
    usePendingMagicLink.getState().hold(token);
    await render(<MagicLinkOpenScreen />);
    expect(await screen.findByText(da.auth.magicLink.invalid)).toBeTruthy();
  });

  it('a 503 says the service is not ready', async () => {
    signInWithMagicLink.mockResolvedValue({ ok: false, kind: 'unavailable' });
    usePendingMagicLink.getState().hold(token);
    await render(<MagicLinkOpenScreen />);
    expect(await screen.findByText(da.auth.error.unavailable)).toBeTruthy();
  });

  // Review F-m6: the third failure kind.
  it('no network says so', async () => {
    signInWithMagicLink.mockResolvedValue({ ok: false, kind: 'network' });
    usePendingMagicLink.getState().hold(token);
    await render(<MagicLinkOpenScreen />);
    expect(await screen.findByText(da.auth.error.network)).toBeTruthy();
    expect(screen.queryByText(da.auth.magicLink.invalid)).toBeNull();
  });

  // Review F-M1: at a cold start the screen mounts while bootstrap still reads the Keychain.
  it('while the session loads it takes nothing, and verifies once it settles signed out', async () => {
    signInWithMagicLink.mockReturnValue(new Promise(() => {}));
    useSession.setState({ status: 'loading' });
    usePendingMagicLink.getState().hold(token);
    await render(<MagicLinkOpenScreen />);
    expect(signInWithMagicLink).not.toHaveBeenCalled();
    expect(usePendingMagicLink.getState().token).toBe(token);
    await act(async () => {
      useSession.setState({ status: 'signed-out' });
    });
    expect(signInWithMagicLink).toHaveBeenCalledTimes(1);
    expect(signInWithMagicLink).toHaveBeenCalledWith(token);
    expect(usePendingMagicLink.getState().token).toBeNull();
  });

  it('a session that settles signed in drops the held link unverified', async () => {
    useSession.setState({ status: 'loading' });
    usePendingMagicLink.getState().hold(token);
    await render(<MagicLinkOpenScreen />);
    await act(async () => {
      useSession.setState({ status: 'signed-in' });
    });
    expect(signInWithMagicLink).not.toHaveBeenCalled();
    expect(usePendingMagicLink.getState().token).toBeNull();
  });
});
