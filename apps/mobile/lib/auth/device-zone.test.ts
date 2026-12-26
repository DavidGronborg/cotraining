import { deviceTimeZone } from './device-zone';

describe('deviceTimeZone', () => {
  it('returns the zone Intl reports', () => {
    expect(deviceTimeZone(() => 'Europe/Oslo')).toBe('Europe/Oslo');
  });

  it.each([undefined, '', '  ', 42])('returns undefined for %j', (v) => {
    expect(deviceTimeZone(() => v)).toBeUndefined();
  });

  it('returns undefined when Intl throws', () => {
    expect(
      deviceTimeZone(() => {
        throw new RangeError('no Intl');
      }),
    ).toBeUndefined();
  });

  it('reads Intl by default', () => {
    expect(deviceTimeZone()).toBe(Intl.DateTimeFormat().resolvedOptions().timeZone || undefined);
  });
});
