// claimFailure over every RescueErrorKind (rework round 2, F-m3): the allowance used is the conflict state, each other
// named 409 code its own refusal words with no Retry, and everything else (offline, the server not ready, an unknown
// 409, a 404 on the claim, an unreadable answer, anything unclassified) the error state with Retry, where only offline
// says nothing was sent. The table lists every kind, and a guard fails when a kind is added without a row.
import { ApiError } from '../../lib/api/http';
import { RESCUE_CODES, type RescueErrorKind, rescueErrorKind } from '../../lib/api/rescue';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { type ClaimFailure, claimFailure } from './refusal';

const TABLE: [RescueErrorKind, ClaimFailure][] = [
  ['no_rescue_available', { state: 'none-left' }],
  ['owner_cannot_rescue', { state: 'refused', key: 'rescue.refusal.owner_cannot_rescue' }],
  ['not_rescuable', { state: 'refused', key: 'rescue.refusal.not_rescuable' }],
  ['already_rescued', { state: 'refused', key: 'rescue.refusal.already_rescued' }],
  ['window_closed', { state: 'refused', key: 'rescue.refusal.window_closed' }],
  ['pact_not_active', { state: 'refused', key: 'rescue.refusal.pact_not_active' }],
  ['network', { state: 'retry', offline: true }],
  ['unavailable', { state: 'retry', offline: false }],
  ['not-found', { state: 'retry', offline: false }],
  ['shape', { state: 'retry', offline: false }],
  ['conflict', { state: 'retry', offline: false }],
  ['other', { state: 'retry', offline: false }],
];

describe('claimFailure', () => {
  it.each(TABLE)('reads %s', (kind, expected) => {
    expect(claimFailure(kind)).toEqual(expected);
  });

  it('has a row for every rescue code and every other kind', () => {
    const kinds = TABLE.map(([k]) => k);
    expect(new Set(kinds).size).toBe(kinds.length);
    for (const code of RESCUE_CODES) expect(kinds).toContain(code);
    expect(kinds).toHaveLength(RESCUE_CODES.length + 6);
  });

  it('every refusal key has words in da and en', () => {
    for (const [, f] of TABLE) {
      if (f.state !== 'refused') continue;
      const code = f.key.replace('rescue.refusal.', '') as keyof typeof en.rescue.refusal;
      expect(typeof da.rescue.refusal[code]).toBe('string');
      expect(typeof en.rescue.refusal[code]).toBe('string');
    }
  });

  it.each([
    ['an unknown 409 code', new ApiError('http', 'x', 409, 'synthetic_unknown_code')],
    ['a 404 on the claim', new ApiError('http', 'x', 404)],
    ['an unreadable answer', new ApiError('shape', 'x')],
  ] as const)('%s is the error state with Retry, not offline', (_name, err) => {
    expect(claimFailure(rescueErrorKind(err))).toEqual({ state: 'retry', offline: false });
  });
});
