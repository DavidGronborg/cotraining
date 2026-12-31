// The Expo push token (WP7, slice wp7-push-client): the address the server's Expo sender sends to. It needs the
// EAS project id (`extra.eas.projectId`, from COTRAINING_EAS_PROJECT_ID); without one no call is made. A device or
// build that cannot have a token (a simulator, no push capability, offline) is `unavailable`. Never throws; the
// token is kept nowhere but the device registration it is sent in.
import Constants from 'expo-constants';
import { getExpoPushTokenAsync } from 'expo-notifications';

import { DEVICE_FIELD_MAX_CHARS } from '../auth/capability';

export type TokenResult = { ok: true; token: string } | { ok: false; reason: 'no-project-id' | 'unavailable' };

export type TokenDeps = {
  projectId: () => string | undefined;
  getToken: (options: { projectId: string }) => Promise<{ data?: unknown } | null | undefined>;
};

function easProjectId(): string | undefined {
  const extra: unknown = Constants.expoConfig?.extra;
  if (typeof extra !== 'object' || extra === null) return undefined;
  const eas: unknown = (extra as Record<string, unknown>).eas;
  if (typeof eas !== 'object' || eas === null) return undefined;
  const id: unknown = (eas as Record<string, unknown>).projectId;
  return typeof id === 'string' && id.length > 0 ? id : undefined;
}

export const defaultTokenDeps: TokenDeps = {
  projectId: easProjectId,
  getToken: (options) => getExpoPushTokenAsync(options),
};

export async function readPushToken(deps: TokenDeps = defaultTokenDeps): Promise<TokenResult> {
  const projectId = deps.projectId();
  if (projectId === undefined) return { ok: false, reason: 'no-project-id' };
  try {
    const answer = await deps.getToken({ projectId });
    const token = answer?.data;
    // The API takes 1 to 200 characters (DeviceRegistration.expo_push_token).
    if (typeof token !== 'string' || token.length === 0 || token.length > DEVICE_FIELD_MAX_CHARS) {
      return { ok: false, reason: 'unavailable' };
    }
    return { ok: true, token };
  } catch {
    return { ok: false, reason: 'unavailable' };
  }
}
