// One session's state in words, shared by Today, Plan week, the pact profile and the verify view: planned, running,
// submitted, approved, auto-approved, disputed (with its reason), missed (with why) or rescued. A state the app does
// not know reads "Status not known", never a blank or a raw key (UX-SPEC 5).
// Its lines are one accessible element whose name joins them, so a screen reader reads the state and its reason as
// one phrase (slice wp8-a11y-pass-1).
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, View } from 'react-native';

import type { PlannedSession } from '../../lib/api/planning';
import { styles as ui } from '../auth/ui';
import { type Verdict, verdictOf } from './verdict';

const STATE_KEY = {
  planned: 'checkin.state.planned',
  running: 'checkin.state.running',
  submitted: 'checkin.state.submitted',
  approved: 'checkin.state.approved',
  'auto-approved': 'checkin.state.autoApproved',
  disputed: 'checkin.state.disputed',
  missed: 'checkin.state.missed',
  rescued: 'checkin.state.rescued',
  unknown: 'checkin.state.unknown',
} as const satisfies Record<Verdict, string>;

const MISSED_REASONS = ['below_minimum', 'day_ended', 'disputed_again', 'dispute_expired'] as const;
type MissedReason = (typeof MISSED_REASONS)[number];

/** The catalogue key of a missed session's reason; an unknown or missing one reads as `other`. */
export function missedReasonKey(reason: string | null): `checkin.missedReason.${MissedReason | 'other'}` {
  return (MISSED_REASONS as readonly string[]).includes(reason ?? '')
    ? `checkin.missedReason.${reason as MissedReason}`
    : 'checkin.missedReason.other';
}

export function stateKey(verdict: Verdict): (typeof STATE_KEY)[Verdict] {
  return STATE_KEY[verdict];
}

/** `prefix` names the session where the line stands alone (its day and time on Today and the profile). */
export function VerdictLine({ session, prefix }: { session: PlannedSession; prefix?: string }): ReactElement {
  const { t } = useTranslation();
  const verdict = verdictOf(session);
  const reason = session.dispute_reason?.trim();
  const lines = [prefix ? `${prefix} · ${t(stateKey(verdict))}` : t(stateKey(verdict))];
  if (verdict === 'missed') lines.push(t(missedReasonKey(session.missed_reason)));
  if ((verdict === 'disputed' || (verdict === 'running' && session.reproof_count > 0)) && reason) {
    lines.push(t('checkin.disputeReason', { reason }));
  }
  return (
    <View
      style={ui.block}
      testID={`verdict-${session.id}`}
      accessible
      accessibilityRole="text"
      accessibilityLabel={lines.join(', ')}
    >
      {lines.map((line, slot) => (
        // A line's slot is its key: the lines are built in a fixed order, and two lines may read the same.
        <Text key={slot} style={ui.label}>
          {line}
        </Text>
      ))}
    </View>
  );
}
