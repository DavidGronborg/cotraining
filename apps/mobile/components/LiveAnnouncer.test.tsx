import { act, render } from '@testing-library/react-native';
import { AccessibilityInfo, Platform } from 'react-native';

import { da } from '../lib/i18n/da';
import '../lib/i18n';
import { useLiveStore, type IndicatorState } from '../lib/live/live-store';
import { LiveAnnouncer } from './LiveAnnouncer';

async function setIndicator(state: IndicatorState) {
  await act(async () => {
    useLiveStore.getState().setIndicator(state);
  });
}

afterEach(async () => {
  await act(async () => {
    useLiveStore.getState().endLive();
  });
  jest.restoreAllMocks();
});

describe('LiveAnnouncer (AC-4.11)', () => {
  it('announces each state on iOS, which has no live region', async () => {
    jest.replaceProperty(Platform, 'OS', 'ios');
    const announce = jest.spyOn(AccessibilityInfo, 'announceForAccessibility').mockImplementation(() => {});
    announce.mockClear(); // jest-expo's AccessibilityInfo mock keeps calls from earlier tests
    await render(<LiveAnnouncer />);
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
    await render(<LiveAnnouncer />);
    await setIndicator('ready');
    expect(announce).not.toHaveBeenCalled();
  });

  it('takes no props and renders nothing', async () => {
    useLiveStore.getState().startLive();
    // @ts-expect-error the announcer takes no props: a caller cannot silence it.
    const { toJSON } = await render(<LiveAnnouncer silent />);
    expect(toJSON()).toBeNull();
  });
});
