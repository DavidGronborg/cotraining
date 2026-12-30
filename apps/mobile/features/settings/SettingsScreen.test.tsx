// Screen 22, Settings, through the real session store with the typed /v1/me client and the token store mocked.
// States per UX-SPEC 5 (loading, load error, offline, saved, "Couldn't save. Retry."), the policy rows, sign-out,
// the data section (Download my data, Delete my account; W11, wp9-retract-and-retention-mobile, whose own tests are in
// features/account/), and the negative control that stays: no push control renders (WP7).
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Linking, Platform } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { checkEachTest } from '../../lib/testing/a11y';
import { signOut as apiSignOut } from '../../lib/api/auth';
import { ApiError } from '../../lib/api/http';
import { getMe, updateMe } from '../../lib/api/me';
import { useSession } from '../../lib/auth/session';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { me, opaque } from '../../lib/testing/fixtures';
import SettingsScreen, { asLocale } from './SettingsScreen';

const mockConstants: { expoConfig: { extra: Record<string, unknown> } } = { expoConfig: { extra: {} } };
jest.mock('expo-constants', () => ({
  __esModule: true,
  default: {
    get expoConfig() {
      return mockConstants.expoConfig;
    },
  },
}));
jest.mock('expo-router', () => {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const { Text } = require('react-native');
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const { cloneElement } = require('react');
  return {
    // `asChild` hands the link's href and press to its child (the shared TextLink's Pressable), as the real Link does;
    // the child keeps its own testID.
    Link: ({ children, href, asChild }: { children: never; href: string; asChild?: boolean }) =>
      asChild ? (
        cloneElement(children, { href, onPress: () => mockNavigate(href) })
      ) : (
        <Text accessibilityRole="link" testID={`link-${href}`} onPress={() => mockNavigate(href)}>
          {children}
        </Text>
      ),
  };
});
const mockNavigate = jest.fn();
jest.mock('../../lib/api/config', () => ({ apiBaseUrl: () => 'http://api.synthetic.test' }));
jest.mock('../../lib/api/me', () => ({ getMe: jest.fn(), updateMe: jest.fn() }));
jest.mock('../../lib/api/account', () => ({
  ...jest.requireActual('../../lib/api/account'),
  requestErasure: jest.fn(),
  requestExport: jest.fn(),
}));
jest.mock('../../lib/api/auth', () => ({ ...jest.requireActual('../../lib/api/auth'), signOut: jest.fn(async () => {}) }));
jest.mock('../../lib/auth/token-store', () => ({
  loadTokens: jest.fn(async () => {
    // eslint-disable-next-line @typescript-eslint/no-require-imports
    const { opaque: synthetic } = require('../../lib/testing/fixtures');
    return { access: synthetic('access'), refresh: synthetic('refresh'), expiresAt: Date.now() + 600_000 };
  }),
  saveTokens: jest.fn(async () => {}),
  clearTokens: jest.fn(async () => {}),
}));

const mockedGetMe = getMe as jest.MockedFunction<typeof getMe>;
const mockedUpdateMe = updateMe as jest.MockedFunction<typeof updateMe>;

const metrics = { frame: { x: 0, y: 0, width: 390, height: 844 }, insets: { top: 47, left: 0, right: 0, bottom: 34 } };
let client: QueryClient;
function wrapper({ children }: { children: ReactNode }) {
  return (
    <QueryClientProvider client={client}>
      <SafeAreaProvider initialMetrics={metrics}>{children}</SafeAreaProvider>
    </QueryClientProvider>
  );
}

/** Every text and accessibility label in the rendered tree. */
function everything(): string[] {
  const out: string[] = [];
  const walk = (node: unknown): void => {
    if (typeof node === 'string') out.push(node);
    else if (Array.isArray(node)) node.forEach(walk);
    else if (node !== null && typeof node === 'object') {
      const n = node as { props?: Record<string, unknown>; children?: unknown };
      const label = n.props?.accessibilityLabel;
      if (typeof label === 'string') out.push(label);
      walk(n.children ?? null);
    }
  };
  walk(screen.toJSON());
  return out;
}

const FORBIDDEN = /push|notifikation|notification/i;

beforeEach(() => {
  jest.clearAllMocks();
  client = new QueryClient({ defaultOptions: { queries: { retry: false }, mutations: { retry: false } } });
  mockConstants.expoConfig = { extra: {} };
  useSession.setState({ status: 'signed-in', me: me(), notice: null, pending: null });
});

afterEach(async () => {
  client.clear();
  useSession.setState({ status: 'loading', me: null, notice: null, pending: null });
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('Settings (screen 22): reading the profile', () => {
  checkEachTest();
  it('shows a loading line while the profile is read', async () => {
    useSession.setState({ me: null });
    mockedGetMe.mockReturnValue(new Promise(() => {}));
    await render(<SettingsScreen />, { wrapper });
    expect(screen.getByText(da.settings.loading)).toBeTruthy();
    expect(screen.getByRole('header', { name: da.settings.title })).toBeTruthy();
  });

  it('a failed read says so and Retry reads again', async () => {
    useSession.setState({ me: null });
    mockedGetMe.mockRejectedValueOnce(new ApiError('http', 'synthetic failure', 500));
    await render(<SettingsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('settings-error')).toBeTruthy());
    expect(screen.getByText(da.settings.loadError)).toBeTruthy();
    mockedGetMe.mockResolvedValueOnce(me());
    await userEvent.setup().press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.getByText(da.settings.language)).toBeTruthy());
    expect(mockedGetMe).toHaveBeenCalledTimes(2);
  });

  it('offline, it says to try again when back', async () => {
    useSession.setState({ me: null });
    mockedGetMe.mockRejectedValue(new ApiError('network', 'no answer'));
    await render(<SettingsScreen />, { wrapper });
    await waitFor(() => expect(screen.getByTestId('settings-offline')).toBeTruthy());
    expect(screen.getByText(da.settings.offline)).toBeTruthy();
  });
});

describe('Settings (screen 22): saving the language', () => {
  checkEachTest();
  it('sends only the locale and confirms in a polite live region', async () => {
    mockedUpdateMe.mockResolvedValue(me({ locale: 'en' }));
    await render(<SettingsScreen />, { wrapper });
    await userEvent.setup().press(screen.getByRole('button', { name: da.home.language.en }));
    await waitFor(() => expect(screen.getByTestId('settings-saved')).toBeTruthy());
    expect(mockedUpdateMe).toHaveBeenCalledTimes(1);
    expect(mockedUpdateMe.mock.calls[0][2]).toEqual({ locale: 'en' });
    const saved = screen.getByTestId('settings-saved');
    expect(saved.props.accessibilityLiveRegion).toBe('polite');
    // The language switched with the saved profile, so the confirmation reads in English.
    expect(screen.getByText(en.settings.saved)).toBeTruthy();
  });

  it('on iOS, speaks the saved line once when it appears, and nothing on mount (slice wp8-a11y-pass-1)', async () => {
    const os = jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    mockedUpdateMe.mockResolvedValue(me({ locale: 'en' }));
    await render(<SettingsScreen />, { wrapper });
    expect(announce).not.toHaveBeenCalled();
    await userEvent.setup().press(screen.getByRole('button', { name: da.home.language.en }));
    await waitFor(() => expect(screen.getByTestId('settings-saved')).toBeTruthy());
    expect(announce).toHaveBeenCalledTimes(1);
    expect(announce).toHaveBeenCalledWith(en.settings.saved);
    announce.mockRestore();
    os.restore();
  });

  it('pressing the language already chosen sends nothing', async () => {

    await render(<SettingsScreen />, { wrapper });
    await userEvent.setup().press(screen.getByRole('button', { name: da.home.language.da }));
    expect(mockedUpdateMe).not.toHaveBeenCalled();
  });

  it('a failed save says "Couldn\'t save. Retry." and Retry sends the same patch again', async () => {
    mockedUpdateMe.mockRejectedValueOnce(new ApiError('http', 'synthetic failure', 500));
    await render(<SettingsScreen />, { wrapper });
    const user = userEvent.setup();
    await user.press(screen.getByRole('button', { name: da.home.language.en }));
    await waitFor(() => expect(screen.getByTestId('settings-save-error')).toBeTruthy());
    expect(screen.getByText(da.settings.saveError)).toBeTruthy();
    expect(screen.queryByTestId('settings-saved')).toBeNull();
    mockedUpdateMe.mockResolvedValueOnce(me({ locale: 'en' }));
    await user.press(screen.getByRole('button', { name: da.retry }));
    await waitFor(() => expect(screen.getByTestId('settings-saved')).toBeTruthy());
    expect(mockedUpdateMe).toHaveBeenCalledTimes(2);
    expect(mockedUpdateMe.mock.calls[1][2]).toEqual({ locale: 'en' });
  });
});

describe('Settings (screen 22): links and sign-out', () => {
  checkEachTest();
  it('links to the profile for name and timezone, and the link navigates there', async () => {
    await render(<SettingsScreen />, { wrapper });
    const link = screen.getByTestId('settings-profile');
    expect(link.props.href).toBe('/profile');
    expect(screen.getByRole('link', { name: da.settings.profile })).toBeTruthy();
    await userEvent.setup().press(link);
    expect(mockNavigate).toHaveBeenCalledWith('/profile');
  });

  it('with no link domain, both policy rows are disabled and say not published', async () => {
    const open = jest.spyOn(Linking, 'openURL').mockResolvedValue(undefined);
    await render(<SettingsScreen />, { wrapper });
    for (const kind of ['privacy', 'terms']) {
      const row = screen.getByTestId(`settings-policy-${kind}`);
      expect(row.props.accessibilityState).toMatchObject({ disabled: true });
      await userEvent.setup().press(row);
    }
    expect(screen.getAllByText(da.settings.notPublished)).toHaveLength(2);
    expect(open).not.toHaveBeenCalled();
    open.mockRestore();
  });

  it('with a link domain, the rows open the page in the profile language', async () => {
    mockConstants.expoConfig = { extra: { linkDomain: 'links.synthetic.test' } };
    const open = jest.spyOn(Linking, 'openURL').mockResolvedValue(undefined);
    await render(<SettingsScreen />, { wrapper });
    expect(screen.queryByText(da.settings.notPublished)).toBeNull();
    const user = userEvent.setup();
    await user.press(screen.getByTestId('settings-policy-privacy'));
    await user.press(screen.getByTestId('settings-policy-terms'));
    expect(open.mock.calls).toEqual([['https://links.synthetic.test/privacy'], ['https://links.synthetic.test/terms']]);
    open.mockRestore();
  });

  it('with an English profile, the rows open the English pages', async () => {
    mockConstants.expoConfig = { extra: { linkDomain: 'links.synthetic.test' } };
    useSession.setState({ me: me({ locale: 'en' }) });
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    const open = jest.spyOn(Linking, 'openURL').mockResolvedValue(undefined);
    await render(<SettingsScreen />, { wrapper });
    const user = userEvent.setup();
    await user.press(screen.getByRole('link', { name: en.settings.privacy }));
    await user.press(screen.getByRole('link', { name: en.settings.terms }));
    expect(open.mock.calls).toEqual([['https://links.synthetic.test/en/privacy'], ['https://links.synthetic.test/en/terms']]);
    open.mockRestore();
  });

  it('signs out', async () => {
    await render(<SettingsScreen />, { wrapper });
    await userEvent.setup().press(screen.getByRole('button', { name: da.profile.signOut }));
    await waitFor(() => expect(useSession.getState().status).toBe('signed-out'));
    expect(apiSignOut).toHaveBeenCalledWith('http://api.synthetic.test', opaque('refresh'));
  });
});

describe('Settings (screen 22): the chosen language', () => {
  checkEachTest();
  it('a profile locale with no catalogue keeps the language the app shows, as the session does', async () => {
    expect(asLocale('en', 'da')).toBe('en');
    expect(asLocale('synthetic-xx', 'en')).toBe('en');
    expect(asLocale('synthetic-xx', 'synthetic-yy')).toBe('da');
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    useSession.setState({ me: me({ locale: 'synthetic-xx' }) });
    await render(<SettingsScreen />, { wrapper });
    const chip = screen.getByRole('button', { name: en.home.language.en });
    expect(chip.props.accessibilityState).toMatchObject({ selected: true });
    expect(screen.getByRole('button', { name: en.home.language.da }).props.accessibilityState).toMatchObject({ selected: false });
  });
});

describe('Settings (screen 22): the data section (WP9)', () => {
  checkEachTest();
  it.each(['da', 'en'] as const)('renders its header and both actions in %s', async (lang) => {
    await act(async () => {
      await useLocaleStore.getState().setLocale(lang);
    });
    const copy = lang === 'da' ? da : en;
    await render(<SettingsScreen />, { wrapper });
    expect(screen.getByRole('header', { name: copy.accountData.title })).toBeTruthy();
    expect(screen.getByText(copy.accountData.intro)).toBeTruthy();
    expect(screen.getByTestId('account-export-request').props.accessibilityLabel).toBe(copy.accountData.export.action);
    expect(screen.getByTestId('account-delete-open').props.accessibilityLabel).toBe(copy.accountData.delete.action);
  });

  it('is not shown while the profile is read', async () => {
    useSession.setState({ me: null });
    mockedGetMe.mockReturnValue(new Promise(() => {}));
    await render(<SettingsScreen />, { wrapper });
    expect(screen.queryByTestId('settings-data')).toBeNull();
  });
});

describe('Settings (screen 22): the WP7 negative control', () => {
  checkEachTest();
  it('renders no push control (WP7)', async () => {
    mockConstants.expoConfig = { extra: { linkDomain: 'links.synthetic.test' } };
    await render(<SettingsScreen />, { wrapper });
    const inDanish = everything();
    expect(inDanish).toContain(da.settings.language);
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    const inEnglish = everything();
    expect(inEnglish).toContain(en.settings.language);
    expect([...inDanish, ...inEnglish].filter((s) => FORBIDDEN.test(s))).toEqual([]);
  });

  it('holds no push key in the settings or data-section copy', () => {
    const keys = [
      ...Object.keys(da.settings),
      ...Object.keys(en.settings),
      ...Object.keys(da.accountData),
      ...Object.keys(en.accountData),
    ];
    expect(keys.filter((k) => /push/i.test(k))).toEqual([]);
  });
});
