import { apiBaseUrl, ConfigurationError } from './config';

const mockConstants: { expoConfig: { extra?: Record<string, unknown> } | null } = {
  expoConfig: null,
};

// The getter reads mockConstants lazily, so the hoisted factory never touches it before it exists.
jest.mock('expo-constants', () => ({
  __esModule: true,
  default: {
    get expoConfig() {
      return mockConstants.expoConfig;
    },
  },
}));

describe('apiBaseUrl', () => {
  it('returns extra.apiBaseUrl from the app config', () => {
    mockConstants.expoConfig = { extra: { apiBaseUrl: 'http://api.synthetic.test' } };
    expect(apiBaseUrl()).toBe('http://api.synthetic.test');
  });

  it('throws a configuration error when the value is missing, never a silent default', () => {
    mockConstants.expoConfig = { extra: {} };
    expect(() => apiBaseUrl()).toThrow(ConfigurationError);
    mockConstants.expoConfig = null;
    expect(() => apiBaseUrl()).toThrow(ConfigurationError);
  });
});
