import { appleSignInConfigured, devSignInEnabled, googleIosClientId, magicLinkEnabled } from './flags';

const mockConstants: { expoConfig: { extra?: Record<string, unknown> } | null } = { expoConfig: null };

jest.mock('expo-constants', () => ({
  __esModule: true,
  default: {
    get expoConfig() {
      return mockConstants.expoConfig;
    },
  },
}));

describe('devSignInEnabled', () => {
  it('is false with no app config or no extra', () => {
    mockConstants.expoConfig = null;
    expect(devSignInEnabled()).toBe(false);
    mockConstants.expoConfig = {};
    expect(devSignInEnabled()).toBe(false);
  });

  it.each([false, 'on', 'true', 1, null])('is false for extra.devSignIn = %j', (v) => {
    mockConstants.expoConfig = { extra: { devSignIn: v } };
    expect(devSignInEnabled()).toBe(false);
  });

  it('is true only for a boolean true', () => {
    mockConstants.expoConfig = { extra: { devSignIn: true } };
    expect(devSignInEnabled()).toBe(true);
  });
});

describe('appleSignInConfigured', () => {
  it('is true only for a boolean true', () => {
    mockConstants.expoConfig = { extra: { appleSignIn: 'on' } };
    expect(appleSignInConfigured()).toBe(false);
    mockConstants.expoConfig = { extra: { appleSignIn: true } };
    expect(appleSignInConfigured()).toBe(true);
  });
});

describe('googleIosClientId', () => {
  it('is undefined when unset or empty, and the id otherwise', () => {
    mockConstants.expoConfig = { extra: {} };
    expect(googleIosClientId()).toBeUndefined();
    mockConstants.expoConfig = { extra: { googleIosClientId: '' } };
    expect(googleIosClientId()).toBeUndefined();
    mockConstants.expoConfig = { extra: { googleIosClientId: '000000000000-synthetic.apps.googleusercontent.com' } };
    expect(googleIosClientId()).toBe('000000000000-synthetic.apps.googleusercontent.com');
  });
});

describe('magicLinkEnabled (W14d)', () => {
  it('is false with no extra, and for anything but a boolean true', () => {
    mockConstants.expoConfig = null;
    expect(magicLinkEnabled()).toBe(false);
    for (const v of [false, 'on', 1, null]) {
      mockConstants.expoConfig = { extra: { magicLink: v } };
      expect(magicLinkEnabled()).toBe(false);
    }
  });

  it('is true only for a boolean true', () => {
    mockConstants.expoConfig = { extra: { magicLink: true } };
    expect(magicLinkEnabled()).toBe(true);
  });
});
