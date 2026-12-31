import { DISPLAY_NAME_MAX, displayNameFromApple } from './apple-name';

// Synthetic names only.
describe('displayNameFromApple', () => {
  it('joins the given and family name', () => {
    expect(displayNameFromApple({ givenName: 'Test', familyName: 'Person' })).toBe('Test Person');
  });

  it('takes the given name alone, or the family name alone', () => {
    expect(displayNameFromApple({ givenName: 'Test', familyName: null })).toBe('Test');
    expect(displayNameFromApple({ givenName: null, familyName: 'Person' })).toBe('Person');
  });

  it('collapses and trims whitespace', () => {
    expect(displayNameFromApple({ givenName: '  Test ', familyName: '  Synthetic   Person ' })).toBe(
      'Test Synthetic Person',
    );
  });

  it('is null for no name at all', () => {
    expect(displayNameFromApple(null)).toBeNull();
    expect(displayNameFromApple(undefined)).toBeNull();
    expect(displayNameFromApple({ givenName: null, familyName: null, nickname: 'ignored' })).toBeNull();
    expect(displayNameFromApple({ givenName: '  ', familyName: '' })).toBeNull();
  });

  it('cuts a long name to the cap', () => {
    const long = displayNameFromApple({ givenName: 'A'.repeat(40), familyName: 'B'.repeat(20) });
    expect(long).toHaveLength(DISPLAY_NAME_MAX);
    expect(DISPLAY_NAME_MAX).toBe(50);
  });
});
