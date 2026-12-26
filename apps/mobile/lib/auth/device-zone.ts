// The device's IANA timezone, sent at sign-up and offered on the profile. Without it the API starts every
// user in Europe/Copenhagen (W3 decision 12). From Intl, so no native module (W4 decision 11).

export function deviceTimeZone(
  resolve: () => unknown = () => Intl.DateTimeFormat().resolvedOptions().timeZone,
): string | undefined {
  try {
    const zone = resolve();
    return typeof zone === 'string' && zone.trim().length > 0 ? zone.trim() : undefined;
  } catch {
    return undefined;
  }
}
