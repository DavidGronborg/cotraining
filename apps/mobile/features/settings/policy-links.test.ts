import { policyLink } from './policy-links';

const mockConstants: { expoConfig: { extra: Record<string, unknown> } } = { expoConfig: { extra: {} } };
jest.mock('expo-constants', () => ({
  __esModule: true,
  default: {
    get expoConfig() {
      return mockConstants.expoConfig;
    },
  },
}));

describe('policyLink (W6 decision 6)', () => {
  it('is undefined while no link domain is configured', () => {
    mockConstants.expoConfig = { extra: {} };
    expect(policyLink('privacy', 'da')).toBeUndefined();
    expect(policyLink('terms', 'en')).toBeUndefined();
    mockConstants.expoConfig = { extra: { linkDomain: '' } };
    expect(policyLink('privacy', 'da')).toBeUndefined();
  });

  it('builds the four pages on the link domain', () => {
    mockConstants.expoConfig = { extra: { linkDomain: 'links.synthetic.test' } };
    expect(policyLink('privacy', 'da')).toBe('https://links.synthetic.test/privacy');
    expect(policyLink('terms', 'da')).toBe('https://links.synthetic.test/terms');
    expect(policyLink('privacy', 'en')).toBe('https://links.synthetic.test/en/privacy');
    expect(policyLink('terms', 'en')).toBe('https://links.synthetic.test/en/terms');
  });
});
