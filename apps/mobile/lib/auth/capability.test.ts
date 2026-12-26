import { capabilityReport, DEVICE_FIELD_MAX_CHARS, deviceReport } from './capability';

describe('capabilityReport', () => {
  it('reports platform, versions and no dual capture by default', () => {
    expect(capabilityReport({ platform: 'ios', osVersion: '19.2', appVersion: '0.1.0' })).toEqual({
      platform: 'ios',
      os_version: '19.2',
      app_version: '0.1.0',
      dual_capture: 'none',
    });
  });

  it('turns a numeric OS version (Android API level) into a string', () => {
    expect(capabilityReport({ platform: 'android', osVersion: 35 })?.os_version).toBe('35');
  });

  it('carries a reported dual capture mode', () => {
    expect(capabilityReport({ platform: 'ios', dualCapture: 'sequential' })?.dual_capture).toBe('sequential');
  });

  it('sends null for a missing or empty version', () => {
    expect(capabilityReport({ platform: 'ios', osVersion: ' ' })).toMatchObject({
      os_version: null,
      app_version: null,
    });
  });

  it('caps the strings at the API limit', () => {
    const long = 'x'.repeat(DEVICE_FIELD_MAX_CHARS + 50);
    const report = capabilityReport({ platform: 'ios', osVersion: long, appVersion: long });
    expect(report?.os_version).toHaveLength(DEVICE_FIELD_MAX_CHARS);
    expect(report?.app_version).toHaveLength(DEVICE_FIELD_MAX_CHARS);
  });

  it('carries no push token', () => {
    expect(Object.keys(capabilityReport({ platform: 'ios' }) ?? {})).not.toContain('expo_push_token');
  });

  it('returns null for a platform the API does not take', () => {
    expect(capabilityReport({ platform: 'web' })).toBeNull();
  });
});

describe('deviceReport', () => {
  it('reads this device (jest-expo runs as ios)', () => {
    expect(deviceReport()).toMatchObject({ platform: 'ios', dual_capture: 'none' });
  });
});
