import { render, screen, userEvent } from '@testing-library/react-native';

import { forgetDevPassphrase, loadDevPassphrase, rememberDevPassphrase } from '../../lib/auth/dev-passphrase';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { checkEachTest, expectAccessibleScreen } from '../../lib/testing/a11y';
import { opaque } from '../../lib/testing/fixtures';
import DevSignInScreen, { TESTERS } from './DevSignInScreen';

jest.mock('expo-router', () => ({ router: { canGoBack: () => false, back: jest.fn(), replace: jest.fn() } }));
jest.mock('../../lib/auth/dev-passphrase', () => ({
  loadDevPassphrase: jest.fn(async () => null),
  rememberDevPassphrase: jest.fn(async () => undefined),
  forgetDevPassphrase: jest.fn(async () => undefined),
}));

const loadPhrase = loadDevPassphrase as jest.Mock;

const signInDev = jest.fn();
const TESTER = 'tester-a@example.test';

beforeEach(() => {
  jest.clearAllMocks();
  useSession.setState({ status: 'signed-out', signInDev });
});

async function fill(email: string, phrase: string, age = true) {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText(da.devSignIn.email), email);
  await user.type(screen.getByLabelText(da.devSignIn.passphrase), phrase);
  if (age) await user.press(screen.getByRole('checkbox', { name: da.devSignIn.age }));
  await user.press(screen.getByRole('button', { name: da.devSignIn.submit }));
}

describe('DevSignInScreen', () => {
  checkEachTest();
  it('signs a synthetic tester in with the address, the passphrase and the 16+ toggle', async () => {
    signInDev.mockResolvedValue({ ok: true });
    await render(<DevSignInScreen />);
    await fill(TESTER, opaque('phrase'));
    expect(signInDev).toHaveBeenCalledWith(TESTER, opaque('phrase'), true);
  });

  it('signs tester A in with one tap and remembers the passphrase after it succeeds', async () => {
    signInDev.mockResolvedValue({ ok: true });
    await render(<DevSignInScreen />);
    const user = userEvent.setup();
    await user.type(screen.getByLabelText(da.devSignIn.passphrase), opaque('phrase'));
    await user.press(screen.getByRole('button', { name: da.devSignIn.asTesterA }));
    expect(signInDev).toHaveBeenCalledWith(TESTERS.a, opaque('phrase'), false);
    expect(rememberDevPassphrase).toHaveBeenCalledWith(opaque('phrase'));
  });

  it('fills a remembered passphrase, so tester B is one tap', async () => {
    loadPhrase.mockResolvedValueOnce(opaque('kept'));
    signInDev.mockResolvedValue({ ok: true });
    await render(<DevSignInScreen />);
    const user = userEvent.setup();
    await user.press(await screen.findByRole('button', { name: da.devSignIn.asTesterB }));
    expect(signInDev).toHaveBeenCalledWith(TESTERS.b, opaque('kept'), false);
  });

  it('keeps the tester buttons off until there is a passphrase', async () => {
    await render(<DevSignInScreen />);
    expect(screen.getByRole('button', { name: da.devSignIn.asTesterA })).toBeDisabled();
    expect(screen.getByRole('button', { name: da.devSignIn.asTesterB })).toBeDisabled();
  });

  it('forgets the passphrase when remember is off', async () => {
    signInDev.mockResolvedValue({ ok: true });
    await render(<DevSignInScreen />);
    const user = userEvent.setup();
    await user.type(screen.getByLabelText(da.devSignIn.passphrase), opaque('phrase'));
    await user.press(screen.getByRole('checkbox', { name: da.devSignIn.remember }));
    await user.press(screen.getByRole('button', { name: da.devSignIn.asTesterA }));
    expect(rememberDevPassphrase).not.toHaveBeenCalled();
    expect(forgetDevPassphrase).toHaveBeenCalled();
  });

  it('forgets a refused passphrase', async () => {
    loadPhrase.mockResolvedValueOnce(opaque('stale'));
    signInDev.mockResolvedValue({ ok: false, kind: 'unauthorized' });
    await render(<DevSignInScreen />);
    const user = userEvent.setup();
    await user.press(await screen.findByRole('button', { name: da.devSignIn.asTesterA }));
    expect(forgetDevPassphrase).toHaveBeenCalled();
    expect(rememberDevPassphrase).not.toHaveBeenCalled();
    expect(screen.getByLabelText(da.devSignIn.passphrase).props.value).toBe('');
  });

  it('masks the passphrase field', async () => {
    await render(<DevSignInScreen />);
    expectAccessibleScreen();
    expect(screen.getByLabelText(da.devSignIn.passphrase).props.secureTextEntry).toBe(true);
  });

  it('refuses an address outside example.test without calling the API', async () => {
    await render(<DevSignInScreen />);
    await fill('someone@synthetic.test', opaque('phrase'));
    expect(signInDev).not.toHaveBeenCalled();
    expect(screen.getByText(da.devSignIn.emailDomain)).toBeTruthy();
    expectAccessibleScreen();
  });

  it('clears the passphrase after a refused attempt', async () => {
    signInDev.mockResolvedValue({ ok: false, kind: 'unauthorized' });
    await render(<DevSignInScreen />);
    await fill(TESTER, opaque('phrase'));
    expect(screen.getByLabelText(da.devSignIn.passphrase).props.value).toBe('');
  });

  it.each([
    ['not-found', da.devSignIn.error.off],
    ['unauthorized', da.devSignIn.error.refused],
    ['invalid', da.devSignIn.error.invalid],
    ['age-required', da.devSignIn.error.age],
    ['unavailable', da.auth.error.unavailable],
  ])('maps %s to its message', async (kind, text) => {
    signInDev.mockResolvedValue({ ok: false, kind });
    await render(<DevSignInScreen />);
    await fill(TESTER, opaque('phrase'), kind !== 'age-required');
    expect(await screen.findByText(text)).toBeTruthy();
    expectAccessibleScreen();
  });
});
