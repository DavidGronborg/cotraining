import { opaque } from '../testing/fixtures';
import { inviteLink, parseInviteInput, parseInvitePath } from './invite-link';

const mockConstants: { expoConfig: { extra: Record<string, unknown> } } = { expoConfig: { extra: {} } };
jest.mock('expo-constants', () => ({
  __esModule: true,
  default: {
    get expoConfig() {
      return mockConstants.expoConfig;
    },
  },
}));

const code = opaque('invite');

describe('parseInvitePath', () => {
  it.each([
    `/i/${code}`,
    `i/${code}`,
    `/i/${code}/`,
    `cotraining://i/${code}`,
    `https://links.synthetic.test/i/${code}`,
    `https://links.synthetic.test/i/${code}?utm=x#top`,
    `/i/${code}?from=share`,
  ])('finds the code in %s', (path) => {
    expect(parseInvitePath(path)).toBe(code);
  });

  it.each([
    '',
    '   ',
    '/',
    '/profile',
    '/oauthredirect',
    `/i/${code}/extra`,
    '/i/',
    `/x/${code}`,
    `http://links.synthetic.test/i/${code}`,
    `other://i/${code}`,
    'https://links.synthetic.test',
    '/i/not a code',
  ])('finds no code in %j', (path) => {
    expect(parseInvitePath(path)).toBeNull();
  });
});

describe('parseInviteInput', () => {
  it('takes a bare code, trimmed', () => {
    expect(parseInviteInput(`  ${code}\n`)).toBe(code);
  });

  it('takes a pasted link', () => {
    expect(parseInviteInput(`cotraining://i/${code}`)).toBe(code);
    expect(parseInviteInput(` https://links.synthetic.test/i/${code} `)).toBe(code);
  });

  it.each(['', '  ', 'two words', 'https://links.synthetic.test/other'])('refuses %j', (text) => {
    expect(parseInviteInput(text)).toBeNull();
  });
});

describe('inviteLink', () => {
  afterEach(() => {
    mockConstants.expoConfig = { extra: {} };
  });

  it('is the custom scheme with no link domain configured', () => {
    expect(inviteLink(code)).toBe(`cotraining://i/${code}`);
  });

  it('is the universal link with a link domain configured', () => {
    mockConstants.expoConfig = { extra: { linkDomain: 'links.synthetic.test' } };
    expect(inviteLink(code)).toBe(`https://links.synthetic.test/i/${code}`);
  });

  it('round-trips through the parser', () => {
    expect(parseInvitePath(inviteLink(code))).toBe(code);
  });
});
