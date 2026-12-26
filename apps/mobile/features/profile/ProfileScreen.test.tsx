import { act, render, screen, userEvent } from '@testing-library/react-native';

import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { me } from '../../lib/testing/fixtures';
import ProfileScreen from './ProfileScreen';

jest.mock('../../lib/auth/device-zone', () => ({ deviceTimeZone: () => 'Europe/Oslo' }));

const updateProfile = jest.fn();
const signOut = jest.fn();
const loadMe = jest.fn();

beforeEach(() => {
  jest.clearAllMocks();
  useSession.setState({ status: 'signed-in', me: me(), updateProfile, signOut, loadMe });
});

describe('ProfileScreen', () => {
  it('shows the profile', async () => {
    await render(<ProfileScreen />);
    expect(screen.getByLabelText(da.profile.displayName).props.value).toBe('user-synthetic-a');
    expect(screen.getByLabelText(da.profile.timezone).props.value).toBe('Europe/Copenhagen');
    expect(screen.getByRole('button', { name: da.home.language.da, selected: true })).toBeTruthy();
  });

  it('reads the profile when the session has none yet', async () => {
    useSession.setState({ me: null });
    loadMe.mockResolvedValue({ ok: true });
    await render(<ProfileScreen />);
    expect(screen.getByText(da.profile.loading)).toBeTruthy();
    expect(loadMe).toHaveBeenCalledTimes(1);
  });

  it('saves only the fields that changed', async () => {
    updateProfile.mockResolvedValue({ ok: true });
    await render(<ProfileScreen />);
    const user = userEvent.setup();
    await user.press(screen.getByRole('button', { name: da.profile.useDeviceZone }));
    await user.press(screen.getByRole('button', { name: da.profile.save }));
    expect(updateProfile).toHaveBeenCalledWith({ timezone: 'Europe/Oslo' });
    expect(await screen.findByText(da.profile.saved)).toBeTruthy();
  });

  it('saves a changed display name, trimmed, and nothing else', async () => {
    updateProfile.mockResolvedValue({ ok: true });
    await render(<ProfileScreen />);
    const user = userEvent.setup();
    const field = screen.getByLabelText(da.profile.displayName);
    await user.clear(field);
    await user.type(field, '  user-synthetic-b  ');
    await user.press(screen.getByRole('button', { name: da.profile.save }));
    expect(updateProfile).toHaveBeenCalledWith({ display_name: 'user-synthetic-b' });
    expect(await screen.findByText(da.profile.saved)).toBeTruthy();
  });

  it('an unchanged or blank display name sends no save', async () => {
    await render(<ProfileScreen />);
    const user = userEvent.setup();
    await user.press(screen.getByRole('button', { name: da.profile.save }));
    await user.clear(screen.getByLabelText(da.profile.displayName));
    await user.press(screen.getByRole('button', { name: da.profile.save }));
    expect(updateProfile).not.toHaveBeenCalled();
  });

  it('an unknown timezone shows the error and keeps the saved value', async () => {
    updateProfile.mockResolvedValue({ ok: false, kind: 'invalid' });
    await render(<ProfileScreen />);
    const user = userEvent.setup();
    const field = screen.getByLabelText(da.profile.timezone);
    await user.clear(field);
    await user.type(field, 'Mars/Olympus');
    await user.press(screen.getByRole('button', { name: da.profile.save }));
    expect(updateProfile).toHaveBeenCalledWith({ timezone: 'Mars/Olympus' });
    expect(await screen.findByText(da.profile.error.timezone)).toBeTruthy();
    expect(screen.getByLabelText(da.profile.timezone).props.value).toBe('Europe/Copenhagen');
  });

  it('changing the language saves it through the session', async () => {
    updateProfile.mockImplementation(async () => {
      useSession.setState({ me: me({ locale: 'en' }) });
      return { ok: true };
    });
    await render(<ProfileScreen />);
    const user = userEvent.setup();
    await user.press(screen.getByRole('button', { name: da.home.language.en }));
    expect(updateProfile).toHaveBeenCalledWith({ locale: 'en' });
  });

  it('sign out calls the session', async () => {
    signOut.mockResolvedValue(undefined);
    await render(<ProfileScreen />);
    const user = userEvent.setup();
    await user.press(screen.getByRole('button', { name: da.profile.signOut }));
    await act(async () => {});
    expect(signOut).toHaveBeenCalledTimes(1);
  });
});
