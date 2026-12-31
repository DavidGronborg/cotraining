// The camera permission port (W15a decision 8): with no adapter mounted it is not available, never granted, and asking
// never reads as blocked (round-1 review, F-M3); a provided adapter is the one in effect. No native module is imported.
import { renderHook } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import { type CameraPermission, CameraPermissionProvider, noCameraPermission, useCameraPermission } from './permission';

describe('the camera permission port', () => {
  it('without an adapter is not available, never granted, and asking never reads as blocked', async () => {
    expect(noCameraPermission.available).toBe(false);
    expect(await noCameraPermission.status()).toBe('undetermined');
    expect(await noCameraPermission.request()).toBe('undetermined');
    await expect(noCameraPermission.openSettings()).resolves.toBeUndefined();
  });

  it('useCameraPermission answers the default with no provider', async () => {
    const { result } = await renderHook(() => useCameraPermission());
    expect(result.current).toBe(noCameraPermission);
  });

  it('useCameraPermission answers the provided adapter', async () => {
    const granting: CameraPermission = {
      available: true,
      status: async () => 'granted',
      request: async () => 'granted',
      openSettings: async () => {},
    };
    const wrapper = ({ children }: { children: ReactNode }) => (
      <CameraPermissionProvider permission={granting}>{children}</CameraPermissionProvider>
    );
    const { result } = await renderHook(() => useCameraPermission(), { wrapper });
    expect(result.current).toBe(granting);
    expect(await result.current.status()).toBe('granted');
  });
});
