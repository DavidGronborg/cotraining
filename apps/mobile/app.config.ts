// The app's configuration, computed from the environment (docs/RELEASE-IOS.md).
//
//   COTRAINING_IOS_BUNDLE_ID   the iOS bundle identifier (open item O1). No default.
//   COTRAINING_EAS_PROJECT_ID  the EAS project id `eas init` prints. No default.
//   EXPO_PUBLIC_API_BASE_URL   the API the app calls; defaults to the local compose api (CLAUDE.md Ports).
//   COTRAINING_BUILD_PROFILE   set by every eas.json build profile; EAS_BUILD_PROFILE is set by EAS itself.
//
// When either profile variable is set this is an EAS build and the config is strict: a missing or
// malformed id throws, so no build is ever signed with a placeholder. Outside a build (tests,
// `expo export`, `expo start`) the bundle id is the plainly invalid placeholder below.
//
// No camera, microphone, photo library or push permission is declared (D6). This file imports no
// other repository file, so Expo's config loader only has to evaluate this one.
import type { ConfigContext, ExpoConfig } from 'expo/config';

type Env = Record<string, string | undefined>;

const PLACEHOLDER_BUNDLE_ID = 'invalid.cotraining.placeholder';
const DEFAULT_API_BASE_URL = 'http://localhost:4710';
const BUNDLE_ID_PATTERN = /^[A-Za-z][A-Za-z0-9-]*(\.[A-Za-z][A-Za-z0-9-]*)+$/;
const UUID_PATTERN = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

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
  const apiBaseUrl = value(env, 'EXPO_PUBLIC_API_BASE_URL') ?? DEFAULT_API_BASE_URL;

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
  }

  return {
    ...base,
    name: 'CoTraining',
    slug: 'cotraining',
    scheme: 'cotraining',
    version: '0.1.0',
    orientation: 'portrait',
    icon: './assets/icon.png',
    userInterfaceStyle: 'automatic',
    ios: {
      bundleIdentifier: bundleId ?? PLACEHOLDER_BUNDLE_ID,
      supportsTablet: false,
      config: { usesNonExemptEncryption: false },
    },
    plugins: ['expo-router'],
    extra: {
      apiBaseUrl,
      ...(projectId !== undefined ? { eas: { projectId } } : {}),
    },
  };
}

export default ({ config }: ConfigContext): ExpoConfig => buildConfig(process.env, config);
