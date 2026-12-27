import { render, screen, userEvent } from '@testing-library/react-native';

import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { checkEachTest, expectAccessibleScreen } from '../../lib/testing/a11y';
import { opaque } from '../../lib/testing/fixtures';
import AgeScreen from './AgeScreen';

const confirmAge = jest.fn();
const cancelAge = jest.fn();

beforeEach(() => {
  jest.clearAllMocks();
  useSession.setState({
    status: 'age-needed',
    pending: { provider: 'google', idToken: opaque('id'), nonce: opaque('nonce') },
    confirmAge,
    cancelAge,
  });
});

describe('AgeScreen (screen 2)', () => {
  checkEachTest();
  it('keeps Continue disabled until the 16+ box is checked', async () => {
    await render(<AgeScreen />);
    expectAccessibleScreen();
    expect(screen.getByRole('button', { name: da.auth.age.continue })).toBeDisabled();
    const user = userEvent.setup();
    await user.press(screen.getByRole('checkbox', { name: da.auth.age.confirm }));
    expect(screen.getByRole('checkbox', { name: da.auth.age.confirm })).toBeChecked();
    expect(screen.getByRole('button', { name: da.auth.age.continue })).toBeEnabled();
    expectAccessibleScreen();
  });

  it('confirming calls the session', async () => {
    confirmAge.mockResolvedValue({ ok: true });
    await render(<AgeScreen />);
    const user = userEvent.setup();
    await user.press(screen.getByRole('checkbox', { name: da.auth.age.confirm }));
    await user.press(screen.getByRole('button', { name: da.auth.age.continue }));
    expect(confirmAge).toHaveBeenCalledTimes(1);
  });

  it('names the provider when the repeat fails', async () => {
    confirmAge.mockResolvedValue({ ok: false, kind: 'http' });
    await render(<AgeScreen />);
    const user = userEvent.setup();
    await user.press(screen.getByRole('checkbox', { name: da.auth.age.confirm }));
    await user.press(screen.getByRole('button', { name: da.auth.age.continue }));
    await screen.findByRole('alert');
    expectAccessibleScreen();
    expect(await screen.findByText('Kunne ikke logge ind med Google. Prøv igen.')).toBeTruthy();
  });

  it('back drops the held credential through the session', async () => {
    await render(<AgeScreen />);
    const user = userEvent.setup();
    await user.press(screen.getByRole('button', { name: da.auth.age.back }));
    expect(cancelAge).toHaveBeenCalledTimes(1);
  });
});
