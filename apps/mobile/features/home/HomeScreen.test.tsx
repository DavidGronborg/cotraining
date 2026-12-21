import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { act, render, screen, userEvent } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { getHealth, HealthError } from '../../lib/api/health';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import HomeScreen from './HomeScreen';

jest.mock('../../lib/api/health', () => {
  const actual = jest.requireActual('../../lib/api/health');
  return { ...actual, getHealth: jest.fn() };
});
jest.mock('../../lib/api/config', () => ({
  apiBaseUrl: () => 'http://api.synthetic.test',
}));

const mockedGetHealth = getHealth as jest.MockedFunction<typeof getHealth>;

function wrapper({ children }: { children: ReactNode }) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false, gcTime: 0 } } });
  return <QueryClientProvider client={client}>{children}</QueryClientProvider>;
}

beforeEach(() => {
  mockedGetHealth.mockReset();
});

afterEach(async () => {
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('HomeScreen', () => {
  it('shows the Danish title and loading text while the health call is pending', async () => {
    mockedGetHealth.mockReturnValue(new Promise(() => {}));
    await render(<HomeScreen />, { wrapper });
    expect(screen.getByText(da.home.title)).toBeTruthy();
    expect(screen.getByText(da.home.health.loading)).toBeTruthy();
  });

  it('shows ok when the api answers', async () => {
    mockedGetHealth.mockResolvedValue({ status: 'ok' });
    await render(<HomeScreen />, { wrapper });
    expect(await screen.findByText(da.home.health.ok)).toBeTruthy();
    expect(mockedGetHealth).toHaveBeenCalledWith('http://api.synthetic.test');
  });

  it('shows a clear error and retries on press', async () => {
    mockedGetHealth.mockRejectedValue(new HealthError('network', 'Network request failed'));
    await render(<HomeScreen />, { wrapper });
    expect(await screen.findByText(da.home.health.error)).toBeTruthy();
    expect(mockedGetHealth).toHaveBeenCalledTimes(1);

    mockedGetHealth.mockResolvedValue({ status: 'ok' });
    const user = userEvent.setup();
    await user.press(screen.getByRole('button', { name: da.home.health.retry }));
    expect(await screen.findByText(da.home.health.ok)).toBeTruthy();
    expect(mockedGetHealth).toHaveBeenCalledTimes(2);
  });

  it('switches to English at runtime', async () => {
    mockedGetHealth.mockResolvedValue({ status: 'ok' });
    await render(<HomeScreen />, { wrapper });
    const user = userEvent.setup();
    await user.press(screen.getByRole('button', { name: da.home.language.en }));
    expect(await screen.findByText(en.home.title)).toBeTruthy();
  });
});
