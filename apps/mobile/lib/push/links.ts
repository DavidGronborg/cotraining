// Where a tapped notification opens (WP7, slice wp7-push-client). Pure and total: it reads `data.kind` and the one
// id a trigger needs, validates the id's shape before it goes into a path, and falls back to Today (`/`) for an
// unknown kind, a missing or malformed id, a signed-out device or a user without a pact (the pact routes do not
// exist then: app/_layout.tsx `hasPact`). It never throws. Every target is a route that exists today.
//
// Named follow-up: `snap_now` opens Today until the capture screen lands (`wp4-*`); then it opens
// `cotraining://capture/<session_id>` (design/ARCHITECTURE.md, the snap-now push).
import { TRIGGER_ACTION, isTriggerKind } from './triggers';

export const TODAY = '/';

export type LinkContext = { signedIn: boolean; hasPact: boolean };

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
const DAY = /^(\d{4})-(\d{2})-(\d{2})$/;

function uuid(value: unknown): string | undefined {
  return typeof value === 'string' && UUID.test(value) ? value.toLowerCase() : undefined;
}

/** A real calendar day in `YYYY-MM-DD`, or undefined. */
function day(value: unknown): string | undefined {
  if (typeof value !== 'string') return undefined;
  const m = DAY.exec(value);
  if (m === null) return undefined;
  const [y, mo, d] = [Number(m[1]), Number(m[2]), Number(m[3])];
  const date = new Date(Date.UTC(y, mo - 1, d));
  return date.getUTCFullYear() === y && date.getUTCMonth() === mo - 1 && date.getUTCDate() === d ? value : undefined;
}

export function routeForNotification(data: unknown, ctx: LinkContext): string {
  try {
    if (!ctx.signedIn || !ctx.hasPact) return TODAY;
    if (typeof data !== 'object' || data === null) return TODAY;
    const d = data as Record<string, unknown>;
    if (!isTriggerKind(d.kind)) return TODAY;
    switch (TRIGGER_ACTION[d.kind]) {
      case 'plan_week':
      case 'view_week':
        return '/plan';
      case 'open_chat':
        return '/chat';
      case 'verify': {
        const id = uuid(d.session_id);
        return id === undefined ? TODAY : `/verify/${id}`;
      }
      case 'rescue': {
        const id = uuid(d.session_id);
        return id === undefined ? TODAY : `/rescue/${id}`;
      }
      case 'week_recap': {
        const week = day(d.week_start);
        return week === undefined ? TODAY : `/recap/${week}`;
      }
      default:
        // start_session, nudge, react, snap_now, view, call_out, prove_it: Today holds each of them.
        return TODAY;
    }
  } catch {
    return TODAY;
  }
}
