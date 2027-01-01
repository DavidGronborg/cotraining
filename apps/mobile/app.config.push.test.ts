// Push in the app config (COTRAINING_PUSH; WP7, slice wp7-push-client). app.config.test.ts's capability block (D6, camera
// since W16b) stays green: without the flag there is no notification plugin, no `aps-environment` and no `extra.push`, and
// the plugin Expo's prebuild auto-applies for the installed package is marked as run, so it writes nothing. With the
// flag the plugin is listed, with the entitlement mode of the build profile. Synthetic identifiers only.
import type { ExpoConfig } from 'expo/config';
import { History } from 'expo/config-plugins';

import { PUSH_OFF_MARK, PUSH_PLUGIN, buildConfig } from './app.config';

const BUNDLE = 'dk.example.synthetic.cotraining';
const PROJECT = '00000000-0000-4000-8000-000000000000';
const API = 'https://api.synthetic.test';
const base = { name: 'ignored-by-config', slug: 'ignored-by-config' };
const ids = { COTRAINING_IOS_BUNDLE_ID: BUNDLE, COTRAINING_EAS_PROJECT_ID: PROJECT, EXPO_PUBLIC_API_BASE_URL: API };

type WithMods = { mods?: { ios?: Record<string, unknown> } };

function pushPlugin(cfg: ExpoConfig): unknown {
  return (cfg.plugins ?? []).find((p) => (Array.isArray(p) ? p[0] : p) === PUSH_PLUGIN);
}

/** The installed package's own plugin, the one prebuild applies; it is a run-once plugin. */
type Plugin = (c: ExpoConfig, props?: unknown) => ExpoConfig;
// eslint-disable-next-line @typescript-eslint/no-require-imports
const pluginModule = require('expo-notifications/app.plugin') as { default?: Plugin } & Plugin;
const withNotifications: Plugin = pluginModule.default ?? pluginModule;

describe('push off (COTRAINING_PUSH unset or not exactly "on")', () => {
  it.each([undefined, 'off', 'ON', 'On', 'true', '1', ''])('declares no push for %j', (raw) => {
    const cfg = buildConfig({ ...ids, ...(raw === undefined ? {} : { COTRAINING_PUSH: raw }) }, base);
    expect(pushPlugin(cfg)).toBeUndefined();
    expect(cfg.extra?.push).toBeUndefined();
    expect(Object.keys(cfg.ios?.entitlements ?? {})).not.toContain('aps-environment');
    expect(History.getHistoryItem(cfg, PUSH_PLUGIN)).toEqual({ name: PUSH_PLUGIN, version: PUSH_OFF_MARK });
  });

  it('makes the auto-applied plugin a no-op: it registers no entitlements or Info.plist mod', () => {
    const cfg = buildConfig({ ...ids, COTRAINING_APPLE_SIGNIN: 'on' }, base);
    const after = withNotifications(cfg) as WithMods;
    expect(after.mods?.ios?.entitlements).toBeUndefined();
    expect(after.mods?.ios?.infoPlist).toBeUndefined();
  });

  it('without the mark the same plugin would write the entitlement (the control)', () => {
    const cfg = buildConfig({ ...ids, COTRAINING_APPLE_SIGNIN: 'on' }, base);
    const unmarked = { ...cfg, _internal: { ...cfg._internal, pluginHistory: {} } };
    expect((withNotifications(unmarked) as WithMods).mods?.ios?.entitlements).toBeDefined();
  });
});

describe('push on (COTRAINING_PUSH=on)', () => {
  it.each([
    ['development', 'development'],
    ['preview', 'development'],
    ['production', 'production'],
  ])('the %s profile lists the plugin with mode %s', (profile, mode) => {
    const cfg = buildConfig({ ...ids, COTRAINING_BUILD_PROFILE: profile, COTRAINING_PUSH: 'on' }, base);
    expect(pushPlugin(cfg)).toEqual([PUSH_PLUGIN, { mode }]);
    expect(cfg.extra?.push).toBe(true);
    expect(History.getHistoryItem(cfg, PUSH_PLUGIN)).toBeNull();
  });

  it('outside a build the mode is development', () => {
    const cfg = buildConfig({ COTRAINING_PUSH: ' on ' }, base);
    expect(pushPlugin(cfg)).toEqual([PUSH_PLUGIN, { mode: 'development' }]);
  });

  it('the listed plugin runs and registers the entitlements mod', () => {
    const cfg = buildConfig({ ...ids, COTRAINING_PUSH: 'on', COTRAINING_APPLE_SIGNIN: 'on' }, base);
    const [, props] = pushPlugin(cfg) as [string, unknown];
    expect((withNotifications(cfg, props) as WithMods).mods?.ios?.entitlements).toBeDefined();
  });

  it('declares the camera (W16b) and no microphone or photo permission with it', () => {
    const cfg = buildConfig({ ...ids, COTRAINING_PUSH: 'on' }, base);
    const keys = Object.keys(cfg.ios?.infoPlist ?? {});
    expect(keys.filter((k) => /Camera|Microphone|PhotoLibrary/.test(k))).toEqual(['NSCameraUsageDescription']);
    expect(cfg.android?.permissions).toEqual(['android.permission.CAMERA']);
    const names = (cfg.plugins ?? []).map((p) => (Array.isArray(p) ? p[0] : p));
    expect(names).not.toContain('expo-camera');
  });
});
