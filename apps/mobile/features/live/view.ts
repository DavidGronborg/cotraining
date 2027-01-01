// Screen 15's state, pure (W16b, wp4-mobile-live-client): whether my partner is training now, from the current week
// as REST answers it (the truth; a live frame only makes the screen read it again). Live when a session of the
// partner's plan or rescues has status `live`; otherwise idle, with the partner's next planned or due session that
// has not started yet (UX-SPEC 6 row 15: "Mette isn't training now", with her next slot). My own sessions never
// count. `now` is milliseconds since the epoch, as features/plan/clock.ts gives it.
import type { PlannedSession, Week } from '../../lib/api/planning';

export type PartnerView = { kind: 'live'; session: PlannedSession } | { kind: 'idle'; next: PlannedSession | undefined };

const UPCOMING: readonly string[] = ['planned', 'due'];

export function partnerView(week: Week | undefined, partnerId: string | undefined, now: number): PartnerView {
  if (week === undefined || partnerId === undefined) return { kind: 'idle', next: undefined };
  const sessions = [
    ...week.plans.filter((p) => p.user_id === partnerId).flatMap((p) => p.sessions),
    ...(week.rescues ?? []),
  ].filter((s) => s.user_id === partnerId);
  const live = sessions.find((s) => s.status === 'live');
  if (live !== undefined) return { kind: 'live', session: live };
  const next = sessions
    .filter((s) => UPCOMING.includes(s.status) && Date.parse(s.slot_start_at) > now)
    .sort((a, b) => Date.parse(a.slot_start_at) - Date.parse(b.slot_start_at))[0];
  return { kind: 'idle', next };
}
