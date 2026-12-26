// Drift test (RT29): google.ts rests on three facts about the installed expo-auth-session that no mock can
// show. If an upgrade changes one of them, this test fails and the adapter must be re-read against the new
// source:
//   1. an installed app (iOS) gets the authorization-code flow, so the prompt result carries no ID token;
//   2. the Google hook honours `shouldAutoExchangeCode` when it is set, so the adapter can turn its exchange
//      off and exchange the single-use code once itself;
//   3. the hook's own exchange sends the request's PKCE `code_verifier`, which the adapter mirrors.
// It also checks that exchangeCodeAsync is exported from the package root, where google.ts imports it.
import { readFileSync } from 'fs';
import { dirname, join } from 'path';

function source(): string {
  const root = dirname(require.resolve('expo-auth-session/package.json'));
  return readFileSync(join(root, 'build', 'providers', 'Google.js'), 'utf8').replace(/\r\n/g, '\n');
}

describe('expo-auth-session as google.ts assumes it', () => {
  it('gives an installed app the authorization-code flow', () => {
    expect(source()).toMatch(
      /const isInstalledApp = Platform\.OS !== 'web';[\s\S]{0,200}if \(config\.clientSecret \|\| isInstalledApp\) \{\s*return ResponseType\.Code;/,
    );
  });

  it('lets the caller turn the hook auto-exchange off', () => {
    expect(source()).toMatch(
      /if \(typeof config\.shouldAutoExchangeCode !== 'undefined'\) \{\s*return config\.shouldAutoExchangeCode;/,
    );
  });

  it("sends the request's code verifier with the code exchange", () => {
    expect(source()).toMatch(/code_verifier: request\?\.codeVerifier/);
  });

  it('exports exchangeCodeAsync from the package root', () => {
    const actual = jest.requireActual<typeof import('expo-auth-session')>('expo-auth-session');
    expect(typeof actual.exchangeCodeAsync).toBe('function');
  });
});
