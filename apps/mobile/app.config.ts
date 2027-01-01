// The app's configuration, computed from the environment (docs/RELEASE-IOS.md).
//
//   COTRAINING_IOS_BUNDLE_ID   the iOS bundle identifier (open item O1). No default.
//   COTRAINING_EAS_PROJECT_ID  the EAS project id `eas init` prints. No default.
//   EXPO_PUBLIC_API_BASE_URL   the API the app calls; defaults to the local compose api (CLAUDE.md Ports).
//   COTRAINING_BUILD_PROFILE   set by every eas.json build profile; EAS_BUILD_PROFILE is set by EAS itself.
//   EXPO_PUBLIC_DEV_SIGNIN     exactly `on` shows the D8 test sign-in (extra.devSignIn). Off by default and
//                              in the development profile; it must be off before any external release (W18).
//   COTRAINING_APPLE_SIGNIN    exactly `on` adds Sign in with Apple and its entitlement (extra.appleSignIn).
//                              Otherwise the entitlement is stripped, so the build works without the capability.
//                              On in eas.json's preview and production profiles (W14d; app.config.test.ts pins it).
//   EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID  the public Google iOS client id (extra.googleIosClientId). No default.
//   COTRAINING_LINK_DOMAIN     the bare host name that serves the invite universal link `https://<host>/i/{code}`
//                              (ios.associatedDomains `applinks:<host>` and extra.linkDomain). No default: unset,
//                              invites use the `cotraining://i/{code}` scheme only. A malformed value throws in
//                              an EAS build and is ignored outside one.
//   COTRAINING_PUSH            exactly `on` adds push (WP7, cotraining-D12): the expo-notifications plugin, whose
//                              `aps-environment` is `production` in the production profile and `development` in every
//                              other, and extra.push, which the app reads before it asks. Otherwise the plugin is
//                              marked as already run, so the copy Expo's prebuild applies for an installed package
//                              writes nothing and the build needs no push capability on its App ID.
//   EXPO_PUBLIC_MAGIC_LINK     exactly `on` shows the "email me a link" entry (extra.magicLink, W14d). Off by
//                              default and set by no eas.json profile: expo.dev only, once the API sends mail.
//
// When either profile variable is set this is an EAS build and the config is strict: a missing or
// malformed id throws, so no build is ever signed with a placeholder. Outside a build (tests,
// `expo export`, `expo start`) the bundle id is the plainly invalid placeholder below.
// A preview or production build also refuses an API address that is missing, not https, or local
// (localhost, loopback or a private network), because the phone could never reach it: TestFlight
// build 1 shipped calling localhost. The development profile keeps the local default.
//
// The camera is declared, always (W16b, slice wp4-dual-capture-module, decision 5): the DualCapture module
// (modules/dual-capture) is autolinked into every build, and iOS terminates a process that touches the camera without
// NSCameraUsageDescription, so a flag would leave that trap in any build without it. iOS gets the usage string in da
// (the default and the fallback) and en through `locales`; Android declares android.permission.CAMERA only. No
// microphone or photo library permission is declared, and no background mode. Push is declared only with
// COTRAINING_PUSH=on (cotraining-D12 lifted D6's build lock for push on David's devices with synthetic
// testers). This file imports no other repository file, so Expo's config loader only has to evaluate this one.
import type { ConfigContext, ExpoConfig } from 'expo/config';
import { type ConfigPlugin, History, withEntitlementsPlist } from 'expo/config-plugins';

type Env = Record<string, string | undefined>;

const APPLE_SIGNIN_ENTITLEMENT = 'com.apple.developer.applesignin';
const GOOGLE_IOS_CLIENT_ID_PATTERN = /^\d+-[a-z0-9]+\.apps\.googleusercontent\.com$/;
// A bare host name: labels of letters, digits and hyphens joined by dots; no scheme, path, port or wildcard.
const LINK_DOMAIN_PATTERN = /^(?=.{1,253}$)[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?(\.[a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?)+$/i;

// The entitlements without Sign in with Apple. Expo's prebuild applies expo-apple-authentication's plugin
// whenever the package is installed, whether or not it is listed in `plugins`, and that plugin writes the
// entitlement; an App ID without the capability then fails signing. The strip below runs after it.
export function withoutAppleSignIn(entitlements: Record<string, unknown>): Record<string, unknown> {
  const { [APPLE_SIGNIN_ENTITLEMENT]: _dropped, ...rest } = entitlements;
  return rest;
}

export const stripAppleSignInEntitlement: ConfigPlugin = (config) =>
  withEntitlementsPlist(config, (mod) => {
    mod.modResults = withoutAppleSignIn(mod.modResults) as typeof mod.modResults;
    return mod;
  });

// Without COTRAINING_PUSH, the push plugin is recorded as run. Expo's prebuild applies expo-notifications' plugin
// whenever the package is installed, and that plugin writes `aps-environment`; it is a run-once plugin, so a
// history entry under its name makes the auto-applied copy a no-op. No mod is registered, so the Apple strip above
// stays the config's only entitlements mod.
export const PUSH_PLUGIN = 'expo-notifications';
export const PUSH_OFF_MARK = 'off: COTRAINING_PUSH is not on';

export const withoutPush: ConfigPlugin = (config) =>
  History.addHistoryItem(config, { name: PUSH_PLUGIN, version: PUSH_OFF_MARK });

// COPY FOR DAVID AND COUNSEL TO READ (W15a decision 11): the iOS camera permission dialog's reason, da and en. It
// names what the camera is used for and who sees the result (the pact partner, SPEC 3.7), nothing more.
export const CAMERA_USAGE = {
  da: 'CoTraining bruger kameraet foran og bagpå til de billeder, der tages under en session, du selv har startet. Kun din makker i pagten ser dem.',
  en: 'CoTraining uses the front and back cameras for the photos taken during a session you start yourself. Only your pact partner sees them.',
} as const;

const PLACEHOLDER_BUNDLE_ID = 'invalid.cotraining.placeholder';
const DEFAULT_API_BASE_URL = 'http://localhost:4710';
const BUNDLE_ID_PATTERN = /^[A-Za-z][A-Za-z0-9-]*(\.[A-Za-z][A-Za-z0-9-]*)+$/;
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const HOSTED_PROFILES = new Set(['preview', 'production']);
const LOCAL_HOST_PATTERN =
  /^(localhost|.*\.localhost|.*\.local|0\.0\.0\.0|127\.\d+\.\d+\.\d+|10\.\d+\.\d+\.\d+|192\.168\.\d+\.\d+|172\.(1[6-9]|2\d|3[01])\.\d+\.\d+|\[::1?\])$/i;

// Why a hosted build cannot use this API address, or undefined when it can.
function hostedApiProblem(url: string | undefined): string | undefined {
  if (url === undefined) return 'is not set';
  let parsed: URL;
  try {
    parsed = new URL(url);
  } catch {
    return `"${url}" is not a URL`;
  }
  if (parsed.protocol !== 'https:') return `"${url}" is not https (iOS blocks plain http)`;
  if (LOCAL_HOST_PATTERN.test(parsed.hostname)) return `"${url}" is a local address the phone cannot reach`;
  return undefined;
}

function value(env: Env, name: string): string | undefined {
  const v = env[name]?.trim();
  return v ? v : undefined;
}

function refuse(message: string): never {
  throw new Error(`cotraining app.config: ${message} See docs/RELEASE-IOS.md.`);
}

export function buildConfig(env: Env, base: Partial<ExpoConfig>): ExpoConfig {
  const profile = value(env, 'COTRAINING_BUILD_PROFILE') ?? value(env, 'EAS_BUILD_PROFILE');
  const strict = profile !== undefined;
  const bundleId = value(env, 'COTRAINING_IOS_BUNDLE_ID');
  const projectId = value(env, 'COTRAINING_EAS_PROJECT_ID');
  const apiBaseUrlSet = value(env, 'EXPO_PUBLIC_API_BASE_URL');
  const apiBaseUrl = apiBaseUrlSet ?? DEFAULT_API_BASE_URL;
  const devSignIn = value(env, 'EXPO_PUBLIC_DEV_SIGNIN') === 'on';
  const appleSignIn = value(env, 'COTRAINING_APPLE_SIGNIN') === 'on';
  const push = value(env, 'COTRAINING_PUSH') === 'on';
  const magicLink = value(env, 'EXPO_PUBLIC_MAGIC_LINK') === 'on';
  const googleIosClientId = value(env, 'EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID');
  const linkDomainSet = value(env, 'COTRAINING_LINK_DOMAIN');
  const linkDomain = linkDomainSet !== undefined && LINK_DOMAIN_PATTERN.test(linkDomainSet) ? linkDomainSet : undefined;

  if (strict) {
    if (bundleId === undefined) {
      refuse(`COTRAINING_IOS_BUNDLE_ID is not set (open item O1) for build profile "${profile}".`);
    }
    if (!BUNDLE_ID_PATTERN.test(bundleId) || /placeholder/i.test(bundleId)) {
      refuse(`COTRAINING_IOS_BUNDLE_ID "${bundleId}" is not a usable bundle identifier.`);
    }
    if (projectId === undefined) {
      refuse(`COTRAINING_EAS_PROJECT_ID is not set for build profile "${profile}" (run eas init).`);
    }
    if (!UUID_PATTERN.test(projectId)) {
      refuse(`COTRAINING_EAS_PROJECT_ID "${projectId}" is not an EAS project id (a UUID).`);
    }
    const apiProblem = HOSTED_PROFILES.has(profile) ? hostedApiProblem(apiBaseUrlSet) : undefined;
    if (apiProblem !== undefined) {
      refuse(`EXPO_PUBLIC_API_BASE_URL ${apiProblem} for build profile "${profile}".`);
    }
    if (googleIosClientId !== undefined && !GOOGLE_IOS_CLIENT_ID_PATTERN.test(googleIosClientId)) {
      refuse(`EXPO_PUBLIC_GOOGLE_IOS_CLIENT_ID "${googleIosClientId}" is not a Google iOS client id.`);
    }
    if (linkDomainSet !== undefined && linkDomain === undefined) {
      refuse(`COTRAINING_LINK_DOMAIN "${linkDomainSet}" is not a bare host name (no scheme, path or port).`);
    }
  }

  // Google's iOS redirect comes back on the reversed client id, so it is a URL scheme of the app.
  const googleScheme =
    googleIosClientId !== undefined
      ? `com.googleusercontent.apps.${googleIosClientId.replace(/\.apps\.googleusercontent\.com$/, '')}`
      : undefined;

  const config: ExpoConfig = {
    ...base,
    name: 'CoTraining',
    slug: 'cotraining',
    scheme: googleScheme !== undefined ? ['cotraining', googleScheme] : 'cotraining',
    version: '0.1.0',
    orientation: 'portrait',
    icon: './assets/icon.png',
    userInterfaceStyle: 'automatic',
    ios: {
      bundleIdentifier: bundleId ?? PLACEHOLDER_BUNDLE_ID,
      supportsTablet: false,
      config: { usesNonExemptEncryption: false },
      ...(linkDomain !== undefined ? { associatedDomains: [`applinks:${linkDomain}`] } : {}),
      // The Sign in with Apple capability, explicit beside the plugin's entitlement (W14d).
      ...(appleSignIn ? { usesAppleSignIn: true } : {}),
      // The camera reason in the default language; `locales` below gives each language its own (W16b).
      infoPlist: { NSCameraUsageDescription: CAMERA_USAGE.da, CFBundleAllowMixedLocalizations: true },
    },
    android: { permissions: ['android.permission.CAMERA'] },
    locales: {
      da: { ios: { NSCameraUsageDescription: CAMERA_USAGE.da } },
      en: { ios: { NSCameraUsageDescription: CAMERA_USAGE.en } },
    },
    plugins: [
      'expo-router',
      // Tokens live in the Keychain only; no Face ID prompt is used, so no Face ID usage string.
      ['expo-secure-store', { faceIDPermission: false }],
      'expo-web-browser',
      ...(appleSignIn ? ['expo-apple-authentication'] : []),
      ...(push ? [[PUSH_PLUGIN, { mode: profile === 'production' ? 'production' : 'development' }] as [string, unknown]] : []),
    ],
    extra: {
      apiBaseUrl,
      devSignIn,
      appleSignIn,
      ...(push ? { push: true } : {}),
      magicLink,
      ...(googleIosClientId !== undefined ? { googleIosClientId } : {}),
      ...(linkDomain !== undefined ? { linkDomain } : {}),
      ...(projectId !== undefined ? { eas: { projectId } } : {}),
    },
  };
  // Without the flag, strip the entitlement that the auto-applied Apple plugin writes. Registered on the
  // config itself, before any plugin, this entitlements mod runs after every plugin's (mods chain in reverse).
  const signed = appleSignIn ? config : stripAppleSignInEntitlement(config);
  return push ? signed : withoutPush(signed);
}

export default ({ config }: ConfigContext): ExpoConfig => buildConfig(process.env, config);
