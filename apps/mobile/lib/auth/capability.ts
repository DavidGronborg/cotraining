// The device-capability report the API takes (POST /v1/me/devices, AC-1.4), without the push token.
// Built here and not sent: the API keys a device on its Expo push token, and push code waits for WP7
// (D6; W4 decision 9). `dual_capture` stays `none` until modules/dual-capture (WP4) reports more.
import Constants from 'expo-constants';
import { Platform } from 'react-native';

import type { DeviceRegistration } from '../api/me';

export type CapabilityReport = Omit<DeviceRegistration, 'expo_push_token'>;

/** The API caps device strings (W3 decision 15). */
export const DEVICE_FIELD_MAX_CHARS = 200;

function cap(value: string | undefined): string | null {
  if (value === undefined || value.trim().length === 0) return null;
  return value.trim().slice(0, DEVICE_FIELD_MAX_CHARS);
}

export function capabilityReport({
  platform,
  osVersion,
  appVersion,
  dualCapture = 'none',
}: {
  platform: string;
  osVersion?: string | number;
  appVersion?: string;
  dualCapture?: DeviceRegistration['dual_capture'];
}): CapabilityReport | null {
  if (platform !== 'ios' && platform !== 'android') return null;
  return {
    platform,
    os_version: cap(osVersion === undefined ? undefined : String(osVersion)),
    app_version: cap(appVersion),
    dual_capture: dualCapture,
  };
}

/** This device's report, or null on a platform the API does not take (web). */
export function deviceReport(): CapabilityReport | null {
  return capabilityReport({
    platform: Platform.OS,
    osVersion: Platform.Version,
    appVersion: Constants.expoConfig?.version,
  });
}
