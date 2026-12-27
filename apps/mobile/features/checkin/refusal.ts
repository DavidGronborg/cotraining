// The catalogue key of a check-in refusal (lib/api/checkin.ts `checkinErrorKind`): every 409 code the check-in
// routes answer has its own plain words; a 404 or an unreadable answer reads as `checkin.refusal.other`.
import type { CheckinErrorKind } from '../../lib/api/checkin';

export function checkinRefusalKey(
  kind: CheckinErrorKind,
): `checkin.refusal.${Exclude<CheckinErrorKind, 'not-found' | 'shape'>}` {
  return kind === 'not-found' || kind === 'shape' ? 'checkin.refusal.other' : `checkin.refusal.${kind}`;
}
