// The notification permission (WP7, slice wp7-push-client). `readPermission` only reads; `askPermission` is the one
// function in the app that shows the system prompt, and it is called only from a tap on Settings' Notifications row
// (never at launch or sign-in: `boundary.test.ts`). On iOS one refusal is final, so the ask is spent only when the
// user asked for it.
//
// The states: `granted`; `undetermined` (never asked: the row offers Turn on); `denied` (refused, the system may ask
// again) and `blocked` (refused for good): both send the user to the system settings; `unsupported` (web, a build
// without the push capability, `extra.push` not set by COTRAINING_PUSH=on, or a module that cannot answer).
import Constants from 'expo-constants';
import { getPermissionsAsync, requestPermissionsAsync } from 'expo-notifications';
import { Linking, Platform } from 'react-native';

export type PushPermission = 'granted' | 'undetermined' | 'denied' | 'blocked' | 'unsupported';

/** What the module answers, as far as this file reads it. */
export type PermissionAnswer = { status?: unknown; granted?: unknown; canAskAgain?: unknown } | null | undefined;

export type PermissionDeps = {
  os: () => string;
  /** The build declares push (app.config.ts `extra.push`, COTRAINING_PUSH=on). */
  built: () => boolean;
  get: () => Promise<PermissionAnswer>;
  request: () => Promise<PermissionAnswer>;
};

function pushBuilt(): boolean {
  const extra: unknown = Constants.expoConfig?.extra;
  return typeof extra === 'object' && extra !== null && (extra as Record<string, unknown>).push === true;
}

export const defaultPermissionDeps: PermissionDeps = {
  os: () => Platform.OS,
  built: pushBuilt,
  get: () => getPermissionsAsync(),
  request: () => requestPermissionsAsync(),
};

export function classify(answer: PermissionAnswer): PushPermission {
  if (typeof answer !== 'object' || answer === null || typeof answer.status !== 'string') return 'unsupported';
  if (answer.granted === true || answer.status === 'granted') return 'granted';
  if (answer.status === 'undetermined') return 'undetermined';
  if (answer.status === 'denied') return answer.canAskAgain === false ? 'blocked' : 'denied';
  return 'unsupported';
}

function supported(deps: PermissionDeps): boolean {
  const os = deps.os();
  return (os === 'ios' || os === 'android') && deps.built();
}

/** Reads the permission; never asks. */
export async function readPermission(deps: PermissionDeps = defaultPermissionDeps): Promise<PushPermission> {
  if (!supported(deps)) return 'unsupported';
  try {
    return classify(await deps.get());
  } catch {
    return 'unsupported';
  }
}

/** Shows the system prompt. Only Settings' Notifications row calls this, through the push store's `ask`. */
export async function askPermission(deps: PermissionDeps = defaultPermissionDeps): Promise<PushPermission> {
  if (!supported(deps)) return 'unsupported';
  try {
    return classify(await deps.request());
  } catch {
    return 'unsupported';
  }
}

/** The app's page in the system settings, where a refused permission is turned on again. */
export function openSystemSettings(): Promise<void> {
  return Linking.openSettings().catch(() => undefined);
}
