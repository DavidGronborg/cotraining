// The camera permission (screen 8, SPEC AC-9.5: requested before the first Start, and a session cannot start without
// it) as a port with no adapter mounted (W15a decision 8; the pattern of features/account/export-file.ts). This slice
// adds no dependency, so there is no camera module to ask: the default says it is not available, so the panel offers
// no camera Start and the session screen says plainly that camera sessions are not in this app yet, and the manual
// Start remains the device path (cotraining-D8; round-1 review, F-M3: never a camera step with untrue copy). The adapter is
// wp4-capture-lib's, which supplies it through `CameraPermissionProvider` in the root of the app; tests inject a
// granting one. Nothing here imports a native module or touches a camera.
import { createContext, createElement, type ReactElement, type ReactNode, useContext } from 'react';

/** `granted`: the camera may be used. `undetermined`: not asked yet. `blocked`: refused, only Settings can change it. */
export type CameraPermissionState = 'granted' | 'undetermined' | 'blocked';

export interface CameraPermission {
  /** Whether a camera adapter is mounted at all. Without one the camera Start is never offered (round-1 review, F-M3). */
  readonly available: boolean;
  /** The permission as it stands, without asking. */
  status(): Promise<CameraPermissionState>;
  /** Ask the person (the OS prompt), and answer what they chose. */
  request(): Promise<CameraPermissionState>;
  /** Open the app's page in the phone's settings, where a blocked permission is changed. */
  openSettings(): Promise<void>;
}

/**
 * No camera yet (no adapter, W15a decision 8): not available, so nothing offers it, and never granted. Asking changes
 * nothing and never reads as blocked: the phone's settings did not turn off a camera this app does not have yet.
 */
export const noCameraPermission: CameraPermission = {
  available: false,
  status: async () => 'undetermined',
  request: async () => 'undetermined',
  openSettings: async () => {},
};

const CameraPermissionContext = createContext<CameraPermission>(noCameraPermission);

/** Supplies the camera permission adapter below it (wp4-capture-lib's; a test's granting one). */
export function CameraPermissionProvider({
  permission,
  children,
}: {
  permission: CameraPermission;
  children: ReactNode;
}): ReactElement {
  return createElement(CameraPermissionContext.Provider, { value: permission }, children);
}

/** The camera permission in effect: the provided adapter, else `noCameraPermission`. */
export function useCameraPermission(): CameraPermission {
  return useContext(CameraPermissionContext);
}
