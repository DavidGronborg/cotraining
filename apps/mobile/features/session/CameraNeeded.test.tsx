// Screen 8 alone: a port the OS has blocked offers Open Settings, never a way to start; the default port (no adapter)
// never claims the phone's settings turned the camera off (round-1 review, F-M3); a granting port returns to the
// consent sheet.
import { render, screen, userEvent, waitFor } from '@testing-library/react-native';
import type { ReactNode } from 'react';

import '../../lib/i18n';
import { da } from '../../lib/i18n/da';
import { checkEachTest } from '../../lib/testing/a11y';
import { CameraNeeded } from './CameraNeeded';
import { type CameraPermission, CameraPermissionProvider } from './permission';

describe('camera needed (screen 8)', () => {
  checkEachTest({ header: false });
  it('blocked by the OS, Allow camera offers Open Settings, and no way to start', async () => {
    const onGranted = jest.fn();
    const blocked: CameraPermission = { available: true, status: async () => 'undetermined', request: async () => 'blocked', openSettings: async () => {} };
    const wrapper = ({ children }: { children: ReactNode }) => (
      <CameraPermissionProvider permission={blocked}>{children}</CameraPermissionProvider>
    );
    await render(<CameraNeeded onGranted={onGranted} onBack={jest.fn()} />, { wrapper });
    expect(screen.getByText(da.session.camera.body)).toBeTruthy();
    await userEvent.setup().press(screen.getByTestId('session-camera-allow'));
    await waitFor(() => expect(screen.getByTestId('session-camera-blocked')).toBeTruthy());
    expect(screen.getByText(da.session.camera.blocked)).toBeTruthy();
    expect(screen.getByTestId('session-camera-settings')).toBeTruthy();
    expect(screen.queryByText(da.session.consent.start)).toBeNull();
    expect(onGranted).not.toHaveBeenCalled();
  });

  it('with no adapter, asking never says the camera is off in the settings', async () => {
    const onGranted = jest.fn();
    await render(<CameraNeeded onGranted={onGranted} onBack={jest.fn()} />);
    await userEvent.setup().press(screen.getByTestId('session-camera-allow'));
    await waitFor(() => expect(screen.getByTestId('session-camera-allow').props.accessibilityState).toMatchObject({ busy: false }));
    expect(screen.queryByTestId('session-camera-blocked')).toBeNull();
    expect(screen.queryByText(da.session.camera.blocked)).toBeNull();
    expect(onGranted).not.toHaveBeenCalled();
  });

  it('Open Settings asks the port to open them', async () => {
    const openSettings = jest.fn(async () => {});
    const blocked: CameraPermission = { available: true, status: async () => 'blocked', request: async () => 'blocked', openSettings };
    const wrapper = ({ children }: { children: ReactNode }) => (
      <CameraPermissionProvider permission={blocked}>{children}</CameraPermissionProvider>
    );
    await render(<CameraNeeded onGranted={jest.fn()} onBack={jest.fn()} />, { wrapper });
    await userEvent.setup().press(screen.getByTestId('session-camera-allow'));
    await waitFor(() => expect(screen.getByTestId('session-camera-settings')).toBeTruthy());
    await userEvent.setup().press(screen.getByTestId('session-camera-settings'));
    expect(openSettings).toHaveBeenCalledTimes(1);
  });

  it('granted returns to the consent sheet', async () => {
    const onGranted = jest.fn();
    const granting: CameraPermission = { available: true, status: async () => 'undetermined', request: async () => 'granted', openSettings: async () => {} };
    const wrapper = ({ children }: { children: ReactNode }) => (
      <CameraPermissionProvider permission={granting}>{children}</CameraPermissionProvider>
    );
    await render(<CameraNeeded onGranted={onGranted} onBack={jest.fn()} />, { wrapper });
    await userEvent.setup().press(screen.getByTestId('session-camera-allow'));
    await waitFor(() => expect(onGranted).toHaveBeenCalledTimes(1));
  });
});
