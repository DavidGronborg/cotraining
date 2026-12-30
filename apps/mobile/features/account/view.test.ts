// The export's state and expiry line (W11, wp9-retract-and-retention-mobile): pure, with a fixed synthetic clock.
import type { ExportResponse } from '../../lib/api/account';
import { exportState, expiryText } from './view';

const EXPIRES = '2026-12-30T10:00:00Z';

function exp(overrides: Partial<ExportResponse> = {}): ExportResponse {
  return {
    export_id: '00000000-0000-7000-8000-0000000000e2',
    status: 'ready',
    created_at: '2026-12-29T10:00:00Z',
    expires_at: EXPIRES,
    size_bytes: 2048,
    ...overrides,
  };
}

describe('exportState', () => {
  it('is ready before it expires', () => {
    expect(exportState(exp(), new Date('2026-12-30T09:59:59Z'))).toBe('ready');
  });

  it('is expired at and after expires_at', () => {
    expect(exportState(exp(), new Date(EXPIRES))).toBe('expired');
    expect(exportState(exp(), new Date('2026-12-31T00:00:00Z'))).toBe('expired');
  });

  it('is expired when the API says so, even before the time', () => {
    expect(exportState(exp({ status: 'expired' }), new Date('2026-12-29T11:00:00Z'))).toBe('expired');
  });
});

describe('expiryText', () => {
  it.each(['da', 'en'])('formats in %s as the platform does', (language) => {
    const want = new Date(EXPIRES).toLocaleString(language, { dateStyle: 'medium', timeStyle: 'short' });
    expect(expiryText(EXPIRES, language)).toBe(want);
    expect(want.length).toBeGreaterThan(0);
  });
});
