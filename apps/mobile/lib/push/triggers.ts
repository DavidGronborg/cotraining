// The server's push triggers and actions, mirrored for the client (WP7, slice wp7-push-client). Pure: no native
// module, no copy. The names are `services/api/cotraining/domain/push_copy.py` `Trigger` and `Action`, and each
// trigger's one action is that file's `CATALOGUE`; `triggers.test.ts` pins both lists. A push names its trigger in
// `data.kind` (the payload contract in docs/DECISIONS.md, W14b decisions).

/** Each trigger and the one action its push carries (`push_copy.CATALOGUE`). */
export const TRIGGER_ACTION = {
  plan_not_set: 'plan_week',
  plan_locked: 'view_week',
  slot_starting: 'start_session',
  partner_due: 'nudge',
  session_started: 'react',
  snap_now: 'snap_now',
  partner_live_snap: 'react',
  session_finished: 'verify',
  verification_pending: 'verify',
  proof_approved: 'view',
  proof_disputed: 'view',
  slot_overdue: 'call_out',
  day_ending: 'prove_it',
  session_missed: 'rescue',
  rescue_expiring: 'rescue',
  week_closed: 'week_recap',
  nudge: 'open_chat',
  call_out: 'open_chat',
  chat_message: 'open_chat',
  reaction: 'open_chat',
} as const;

export type TriggerKind = keyof typeof TRIGGER_ACTION;
export type PushAction = (typeof TRIGGER_ACTION)[TriggerKind];

export const TRIGGER_KINDS = Object.keys(TRIGGER_ACTION) as TriggerKind[];

/** The 13 actions, in `push_copy.Action` order. */
export const PUSH_ACTIONS: readonly PushAction[] = [
  'plan_week',
  'view_week',
  'start_session',
  'nudge',
  'react',
  'snap_now',
  'verify',
  'view',
  'call_out',
  'prove_it',
  'rescue',
  'week_recap',
  'open_chat',
];

export function isTriggerKind(value: unknown): value is TriggerKind {
  return typeof value === 'string' && Object.prototype.hasOwnProperty.call(TRIGGER_ACTION, value);
}

/** The Android channels the trigger table needs (design/ARCHITECTURE.md: `snap-now` high importance). */
export type ChannelId = 'snap-now' | 'reminders' | 'nudges';

const REMINDERS: ReadonlySet<TriggerKind> = new Set<TriggerKind>([
  'plan_not_set',
  'slot_starting',
  'day_ending',
  'rescue_expiring',
  'verification_pending',
]);

/** The channel a trigger's push goes to: `snap_now` alone on `snap-now`, the self reminders on `reminders`,
 * everything else (and an unknown kind) on `nudges`. */
export function channelForKind(kind: unknown): ChannelId {
  if (kind === 'snap_now') return 'snap-now';
  if (isTriggerKind(kind) && REMINDERS.has(kind)) return 'reminders';
  return 'nudges';
}

/** The iOS category of a trigger's push: its action's name, or undefined for an unknown kind. */
export function categoryForKind(kind: unknown): PushAction | undefined {
  return isTriggerKind(kind) ? TRIGGER_ACTION[kind] : undefined;
}
