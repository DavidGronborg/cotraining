import { act, isHiddenFromAccessibility, render, screen } from '@testing-library/react-native';
import type { ReactNode } from 'react';
import { AccessibilityInfo, Platform } from 'react-native';
import { SafeAreaProvider } from 'react-native-safe-area-context';

import { da } from '../lib/i18n/da';
import { en } from '../lib/i18n/en';
import '../lib/i18n';
import { useLocaleStore } from '../lib/i18n/locale-store';
import { useLiveStore, type IndicatorState } from '../lib/live/live-store';
import { CameraLivePill } from './CameraLivePill';
import { PILL_OFFSET } from './metrics';

// Synthetic insets: a notched phone.
const metrics = {
  frame: { x: 0, y: 0, width: 390, height: 844 },
  insets: { top: 47, left: 0, right: 0, bottom: 34 },
};

function wrapper({ children }: { children: ReactNode }) {
  return <SafeAreaProvider initialMetrics={metrics}>{children}</SafeAreaProvider>;
}

async function setIndicator(state: IndicatorState) {
  await act(async () => {
    useLiveStore.getState().setIndicator(state);
  });
}

afterEach(async () => {
  await act(async () => {
    useLiveStore.getState().endLive();
    await useLocaleStore.getState().setLocale('da');
  });
  jest.restoreAllMocks();
});

describe('CameraLivePill (AC-4.11)', () => {
  it('renders nothing while no session is live', async () => {
    await render(<CameraLivePill />, { wrapper });
    expect(screen.queryByTestId('camera-live-pill')).toBeNull();
  });

  it('shows the Danish accessible name and state once a session goes live', async () => {
    useLiveStore.getState().startLive();
    await render(<CameraLivePill />, { wrapper });
    const pill = screen.getByLabelText(da.camera.name);
    expect(pill.props.accessibilityValue).toEqual({ text: da.camera.state.live });
    expect(screen.getByText(da.camera.state.live)).toBeTruthy();
  });

  it('shows the English accessible name after the language switches', async () => {
    useLiveStore.getState().startLive();
    await render(<CameraLivePill />, { wrapper });
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    const pill = screen.getByLabelText(en.camera.name);
    expect(pill.props.accessibilityValue).toEqual({ text: en.camera.state.live });
  });

  it('gives each of the four states its own words, and capturing its own filled lens', async () => {
    useLiveStore.getState().startLive();
    await render(<CameraLivePill />, { wrapper });
    const seen = new Set<string>();
    for (const state of ['live', 'ready', 'capturing', 'off'] as const) {
      await setIndicator(state);
      const value = screen.getByTestId('camera-live-pill').props.accessibilityValue.text as string;
      expect(value).toBe(da.camera.state[state]);
      seen.add(value);
      expect(screen.queryByTestId('lens-mark-filled') !== null).toBe(state === 'capturing');
      expect(screen.queryByTestId('lens-mark-strike') !== null).toBe(state === 'off');
    }
    expect(seen.size).toBe(4);
  });

  it('goes away when the session ends', async () => {
    useLiveStore.getState().startLive();
    await render(<CameraLivePill />, { wrapper });
    expect(screen.getByTestId('camera-live-pill')).toBeTruthy();
    await act(async () => {
      useLiveStore.getState().endLive();
    });
    expect(screen.queryByTestId('camera-live-pill')).toBeNull();
  });

  it('is not hidden from accessibility, takes no touches, and sits under the status bar', async () => {
    useLiveStore.getState().startLive();
    await render(<CameraLivePill />, { wrapper });
    const pill = screen.getByTestId('camera-live-pill');
    expect(isHiddenFromAccessibility(pill)).toBe(false);
    expect(pill.props.pointerEvents).toBe('none');
    expect(pill.props.accessibilityLiveRegion).toBe('polite');
    const flat = [pill.props.style].flat(Infinity).reduce((a, b) => ({ ...a, ...(b || {}) }), {});
    expect(flat.top).toBe(metrics.insets.top + PILL_OFFSET);
    expect(flat.position).toBe('absolute');
  });

  it('accepts no prop that could hide it', async () => {
    useLiveStore.getState().startLive();
    // @ts-expect-error the pill takes no props: a caller cannot hide or restyle it.
    await render(<CameraLivePill hidden />, { wrapper });
    expect(screen.getByLabelText(da.camera.name)).toBeTruthy();
  });

  it('announces each state on iOS, which has no live region', async () => {
    jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    await render(<CameraLivePill />, { wrapper });
    expect(announce).not.toHaveBeenCalled();
    await act(async () => {
      useLiveStore.getState().startLive();
    });
    expect(announce).toHaveBeenLastCalledWith(da.camera.state.live);
    await setIndicator('capturing');
    expect(announce).toHaveBeenLastCalledWith(da.camera.state.capturing);
    expect(announce).toHaveBeenCalledTimes(2);
  });

  it('leaves the announcement to the live region on Android', async () => {
    jest.replaceProperty(Platform, 'OS', 'android');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    useLiveStore.getState().startLive();
    await render(<CameraLivePill />, { wrapper });
    await setIndicator('ready');
    expect(announce).not.toHaveBeenCalled();
  });
});
