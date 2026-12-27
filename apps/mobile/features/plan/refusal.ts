// The catalogue key of a planning refusal (lib/api/planning.ts `planningErrorKind`): every 409 code of W6
// decision 7 has its own plain words; a 404 or an unreadable answer reads as "Something went wrong".
import type { PlanningErrorKind } from '../../lib/api/planning';

export function refusalKey(kind: PlanningErrorKind): `plan.refusal.${Exclude<PlanningErrorKind, 'not-found' | 'shape'>}` {
  return kind === 'not-found' || kind === 'shape' ? 'plan.refusal.other' : `plan.refusal.${kind}`;
}
