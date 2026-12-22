import { act, render, screen, userEvent } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { da } from '../lib/i18n/da';
import { en } from '../lib/i18n/en';
import '../lib/i18n';
import { useLocaleStore } from '../lib/i18n/locale-store';
import { MIN_TARGET, PILL_CLEARANCE, PILL_OFFSET, PILL_RESERVE } from './metrics';
import { ScreenHeader } from './ScreenHeader';
import { TabBar } from './TabBar';

const metrics = {
  frame: { x: 0, y: 0, width: 390, height: 844 },
  insets: { top: 47, left: 0, right: 0, bottom: 34 },
};

function wrapper({ children }: { children: ReactNode }) {
  return <SafeAreaProvider initialMetrics={metrics}>{children}</SafeAreaProvider>;
}

function flatStyle(style: unknown): Record<string, unknown> {
  return [style].flat(Infinity).reduce<Record<string, unknown>>((a, s) => ({ ...a, ...(s as object) }), {});
}

afterEach(async () => {
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('ScreenHeader', () => {
  it('shows the title as a header and reserves the pill under the status bar', async () => {
    await render(<ScreenHeader title="I dag" />, { wrapper });
    expect(screen.getByRole('header', { name: 'I dag' })).toBeTruthy();
    expect(flatStyle(screen.getByTestId('screen-header').props.style).paddingTop).toBe(
      metrics.insets.top + PILL_CLEARANCE,
    );
  });

  it('starts its content row below the pill, so the pill covers no part of it', async () => {
    // The pill sits at insets.top + PILL_OFFSET and is at least PILL_RESERVE tall (CameraLivePill).
    await render(<ScreenHeader title="I dag" onBack={() => {}} />, { wrapper });
    const paddingTop = flatStyle(screen.getByTestId('screen-header').props.style).paddingTop;
    expect(paddingTop).toBeGreaterThanOrEqual(metrics.insets.top + PILL_OFFSET + PILL_RESERVE);
  });

  it('has no back control without onBack', async () => {
    await render(<ScreenHeader title="I dag" />, { wrapper });
    expect(screen.queryByRole('button')).toBeNull();
  });

  it('has a labelled back control of at least 44 pt that calls onBack, in da and en', async () => {
    const onBack = jest.fn();
    await render(<ScreenHeader title="I dag" onBack={onBack} />, { wrapper });
    const back = screen.getByRole('button', { name: da.nav.back });
    const style = flatStyle(back.props.style);
    expect(style.minWidth).toBeGreaterThanOrEqual(MIN_TARGET);
    expect(style.minHeight).toBeGreaterThanOrEqual(MIN_TARGET);
    await userEvent.setup().press(back);
    expect(onBack).toHaveBeenCalledTimes(1);
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    expect(screen.getByRole('button', { name: en.nav.back })).toBeTruthy();
  });

  it('renders a trailing slot', async () => {
    await render(<ScreenHeader title="I dag" trailing={<ScreenHeader title="synthetic trailing" />} />, { wrapper });
    expect(screen.getByRole('header', { name: 'synthetic trailing' })).toBeTruthy();
  });
});

describe('TabBar', () => {
  const items = [
    { key: 'today', label: 'I dag' },
    { key: 'pact', label: 'Pagt' },
    { key: 'you', label: 'Dig' },
  ] as const;

  it('is a labelled tablist with one selected tab carrying the marker', async () => {
    await render(<TabBar items={items} activeKey="pact" onSelect={() => {}} />, { wrapper });
    // The tablist is a container, not one accessibility element (that would swallow its tabs): read its props.
    const bar = screen.getByTestId('tab-bar');
    expect(bar.props.accessibilityRole).toBe('tablist');
    expect(bar.props.accessibilityLabel).toBe(da.nav.tabs);
    const tabs = screen.getAllByRole('tab');
    expect(tabs).toHaveLength(3);
    expect(tabs.map((t) => t.props.accessibilityState?.selected)).toEqual([false, true, false]);
    expect(screen.getAllByTestId('tab-marker')).toHaveLength(1);
    expect(screen.getByRole('tab', { name: 'Pagt' })).toBeTruthy();
    for (const tab of tabs) {
      const style = flatStyle(tab.props.style);
      expect(style.minHeight).toBeGreaterThanOrEqual(MIN_TARGET);
      expect(style.minWidth).toBeGreaterThanOrEqual(MIN_TARGET);
    }
  });

  it('calls onSelect with the pressed key', async () => {
    const onSelect = jest.fn();
    await render(<TabBar items={items} activeKey="today" onSelect={onSelect} />, { wrapper });
    await userEvent.setup().press(screen.getByRole('tab', { name: 'Dig' }));
    expect(onSelect).toHaveBeenCalledWith('you');
  });

  it('names the tablist in English after the switch', async () => {
    await render(<TabBar items={items} activeKey="today" onSelect={() => {}} />, { wrapper });
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    expect(screen.getByTestId('tab-bar').props.accessibilityLabel).toBe(en.nav.tabs);
  });
});
