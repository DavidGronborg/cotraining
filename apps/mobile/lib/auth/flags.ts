// The sign-in switches, read from the app config (app.config.ts `extra`), like lib/api/config.ts reads
// the API address. One function per switch, so the route guard and the entry link read the same value.
import Constants from 'expo-constants';

function extra(): Record<string, unknown> {
  const value: unknown = Constants.expoConfig?.extra;
  return typeof value === 'object' && value !== null ? (value as Record<string, unknown>) : {};
}

/**
 * The D8 test sign-in. Only a boolean `true` counts (app.config.ts sets it for EXPO_PUBLIC_DEV_SIGNIN=on
 * only). It must be off before any external release (W18).
 */
export function devSignInEnabled(): boolean {
  return extra().devSignIn === true;
}

/** Sign in with Apple is built in (COTRAINING_APPLE_SIGNIN=on, which adds the entitlement). */
export function appleSignInConfigured(): boolean {
  return extra().appleSignIn === true;
}

/**
 * The "email me a link" entry (EXPO_PUBLIC_MAGIC_LINK=on, W14d). Off by default; David turns it on on
 * expo.dev once the API sends mail (docs/RELEASE-IOS.md). Only a boolean `true` counts.
 */
export function magicLinkEnabled(): boolean {
  return extra().magicLink === true;
}

/** The public Google iOS client id, or undefined while Google sign-in is not set up. */
export function googleIosClientId(): string | undefined {
  const value = extra().googleIosClientId;
  return typeof value === 'string' && value.length > 0 ? value : undefined;
}
