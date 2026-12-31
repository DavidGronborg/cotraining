import { act, render, screen, userEvent } from '@testing-library/react-native';

import { devSignInEnabled, magicLinkEnabled } from '../../lib/auth/flags';
import { appleAvailability, signInWithApple } from '../../lib/auth/providers/apple';
import { googleAvailability } from '../../lib/auth/providers/google';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { checkEachTest, expectAccessibleScreen } from '../../lib/testing/a11y';
import { opaque } from '../../lib/testing/fixtures';
import WelcomeScreen from './WelcomeScreen';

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
jest.mock('../../lib/auth/flags', () => ({
  devSignInEnabled: jest.fn(() => false),
  magicLinkEnabled: jest.fn(() => false),
}));
jest.mock('../../lib/auth/providers/apple', () => ({ appleAvailability: jest.fn(), signInWithApple: jest.fn() }));
jest.mock('../../lib/auth/providers/google', () => ({
  googleAvailability: jest.fn(() => 'not-configured'),
  useGoogleSignIn: jest.fn(() => ({ ready: true, signIn: jest.fn() })),
}));

const apple = appleAvailability as jest.Mock;
const appleSignIn = signInWithApple as jest.Mock;
const google = googleAvailability as jest.Mock;
const devFlag = devSignInEnabled as jest.Mock;
const magicFlag = magicLinkEnabled as jest.Mock;
const signInWithProvider = jest.fn();

const credential = { provider: 'apple' as const, idToken: opaque('id'), nonce: opaque('nonce') };

beforeEach(() => {
  jest.clearAllMocks();
  apple.mockResolvedValue('not-configured');
  google.mockReturnValue('not-configured');
  devFlag.mockReturnValue(false);
  magicFlag.mockReturnValue(false);
  useSession.setState({ status: 'signed-out', notice: null, signInWithProvider });
});

describe('WelcomeScreen (screen 1)', () => {
  checkEachTest();
  it('says plainly that Apple and Google are not set up, with no button and no crash', async () => {
    await render(<WelcomeScreen />);
    expect(await screen.findByText(da.auth.apple.notConfigured)).toBeTruthy();
    expect(screen.getByText(da.auth.google.notConfigured)).toBeTruthy();
    expect(screen.queryByRole('button')).toBeNull();
    expectAccessibleScreen();
  });

  it('says so when the device cannot use Apple sign-in', async () => {
    apple.mockResolvedValue('unavailable');
    await render(<WelcomeScreen />);
    expect(await screen.findByText(da.auth.apple.unavailable)).toBeTruthy();
    expectAccessibleScreen();
  });

  it('signs in with Apple: a spinner with the label kept, then the session', async () => {
    apple.mockResolvedValue('ready');
    let finish: (v: unknown) => void = () => {};
    appleSignIn.mockReturnValue(new Promise((r) => (finish = r)));
    signInWithProvider.mockResolvedValue({ ok: true });
    await render(<WelcomeScreen />);
    const user = userEvent.setup();
    await user.press(await screen.findByRole('button', { name: da.auth.apple.button }));
    expect(screen.getByRole('button', { name: da.auth.apple.button })).toBeDisabled();
    expectAccessibleScreen();
    expect(screen.getByText(da.auth.apple.button)).toBeTruthy();
    await act(async () => finish({ kind: 'credential', credential }));
    expect(signInWithProvider).toHaveBeenCalledWith(credential);
  });

  it('locks the Google button while an Apple sign-in runs: one sign-in at a time', async () => {
    apple.mockResolvedValue('ready');
    google.mockReturnValue('ready');
    let finish: (v: unknown) => void = () => {};
    appleSignIn.mockReturnValue(new Promise((r) => (finish = r)));
    signInWithProvider.mockResolvedValue({ ok: true });
    await render(<WelcomeScreen />);
    const user = userEvent.setup();
    const appleButton = await screen.findByRole('button', { name: da.auth.apple.button });
    expect(screen.getByRole('button', { name: da.auth.google.button })).toBeEnabled();
    await user.press(appleButton);
    expect(screen.getByRole('button', { name: da.auth.google.button })).toBeDisabled();
    await act(async () => finish({ kind: 'cancelled' }));
    expect(screen.getByRole('button', { name: da.auth.google.button })).toBeEnabled();
  });

  it('shows no error when the user cancels', async () => {
    apple.mockResolvedValue('ready');
    appleSignIn.mockResolvedValue({ kind: 'cancelled' });
    await render(<WelcomeScreen />);
    const user = userEvent.setup();
    await user.press(await screen.findByRole('button', { name: da.auth.apple.button }));
    expect(screen.queryByRole('alert')).toBeNull();
    expect(signInWithProvider).not.toHaveBeenCalled();
  });

  it('names the provider when the sign-in fails', async () => {
    apple.mockResolvedValue('ready');
    appleSignIn.mockResolvedValue({ kind: 'credential', credential });
    signInWithProvider.mockResolvedValue({ ok: false, kind: 'unauthorized' });
    await render(<WelcomeScreen />);
    const user = userEvent.setup();
    await user.press(await screen.findByRole('button', { name: da.auth.apple.button }));
    expect(await screen.findByText('Kunne ikke logge ind med Apple. Prøv igen.')).toBeTruthy();
  });

  it('says the service is not ready on a 503, not that the credential was bad', async () => {
    apple.mockResolvedValue('ready');
    appleSignIn.mockResolvedValue({ kind: 'credential', credential });
    signInWithProvider.mockResolvedValue({ ok: false, kind: 'unavailable' });
    await render(<WelcomeScreen />);
    const user = userEvent.setup();
    await user.press(await screen.findByRole('button', { name: da.auth.apple.button }));
    expect(await screen.findByText(da.auth.error.unavailable)).toBeTruthy();
    expectAccessibleScreen();
  });

  it('offers the Google button when Google is configured', async () => {
    google.mockReturnValue('ready');
    await render(<WelcomeScreen />);
    expect(await screen.findByRole('button', { name: da.auth.google.button })).toBeTruthy();
    expectAccessibleScreen();
  });

  it('shows the session notice', async () => {
    useSession.setState({ notice: 'auth.error.expired' });
    await render(<WelcomeScreen />);
    expect(await screen.findByText(da.auth.error.expired)).toBeTruthy();
    expectAccessibleScreen();
  });

  it('has no test sign-in link with the flag off', async () => {
    await render(<WelcomeScreen />);
    await screen.findByText(da.auth.apple.notConfigured);
    expect(screen.queryByText(da.devSignIn.link)).toBeNull();
  });

  it('has the test sign-in link with the flag on', async () => {
    devFlag.mockReturnValue(true);
    await render(<WelcomeScreen />);
    expect(await screen.findByText(da.devSignIn.link)).toBeTruthy();
    expect(screen.getByRole('link', { name: da.devSignIn.link }).props.href).toBe('/welcome/dev');
    expectAccessibleScreen();
  });

  it('has no "email me a link" entry by default (W14d)', async () => {
    await render(<WelcomeScreen />);
    await screen.findByText(da.auth.apple.notConfigured);
    expect(screen.queryByText(da.auth.magicLink.entry)).toBeNull();
  });

  it('has the "email me a link" entry with the flag on, Apple and Google unchanged (W14d)', async () => {
    magicFlag.mockReturnValue(true);
    await render(<WelcomeScreen />);
    expect(await screen.findByText(da.auth.magicLink.entry)).toBeTruthy();
    expect(screen.getByRole('link', { name: da.auth.magicLink.entry }).props.href).toBe('/welcome/email-link');
    expect(screen.getByText(da.auth.apple.notConfigured)).toBeTruthy();
    expect(screen.getByText(da.auth.google.notConfigured)).toBeTruthy();
    expectAccessibleScreen();
  });
});
