// How the rescue screen reads a failed claim (lib/api/rescue.ts `rescueErrorKind`). The week's allowance used
// (`no_rescue_available`) is the conflict state of UX-SPEC screen 19: "No rescues left this week.", the same words
// as the pre-check. Every other 409 code the rescue route answers has its own plain words and no Retry, because
// sending again would be refused again. Anything else (offline, the server not ready, an unknown conflict, an
// unreadable answer) is the error state: "Couldn't send the offer." with Retry, and offline also says nothing was sent.
import type { RescueCode, RescueErrorKind } from '../../lib/api/rescue';

export type ClaimFailure =
  | { state: 'none-left' }
  | { state: 'refused'; key: `rescue.refusal.${Exclude<RescueCode, 'no_rescue_available'>}` }
  | { state: 'retry'; offline: boolean };

export function claimFailure(kind: RescueErrorKind): ClaimFailure {
  switch (kind) {
    case 'no_rescue_available':
      return { state: 'none-left' };
    case 'owner_cannot_rescue':
    case 'not_rescuable':
    case 'already_rescued':
    case 'window_closed':
    case 'pact_not_active':
      return { state: 'refused', key: `rescue.refusal.${kind}` };
    default:
      return { state: 'retry', offline: kind === 'network' };
  }
}
