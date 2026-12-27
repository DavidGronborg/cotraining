// One rescue row (a session with `rescue_of`, from `week.rescues`; never in `plan.sessions`): who rescues, when it was
// claimed, its state, and what I may do with it. On my own rescue row the landed manual check-in (CheckInPanel: Start,
// running, End); on my partner's, Verify while `canVerify` holds, which opens `/verify/<id>` (the owner of the miss
// approves or disputes the rescue, never the rescuer, AC-5.1). Plan week lists a locked week's rescue rows with it;
// Today mounts it for my own open rescue with `secondary` keys, since Today keeps one primary key (AC-8.3). Its label
// is empty by contract (services/api/cotraining/app/checkin/rescue.py `rescue_record`), so it never shows the label.
import { useRouter } from 'expo-router';
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, View } from 'react-native';

import type { PlannedSession } from '../../lib/api/planning';
import { ActionButton, styles as ui } from '../auth/ui';
import { CheckInPanel } from '../checkin/CheckInPanel';
import { canVerify } from '../checkin/verdict';
import { VerdictLine } from '../checkin/VerdictLine';
import { slotText } from '../plan/week';

export function RescueRowItem({
  session,
  weekStatus,
  tz,
  myId,
  partnerName,
  now,
  secondary = false,
}: {
  session: PlannedSession;
  weekStatus: string;
  tz: string;
  myId: string | undefined;
  partnerName: string;
  now: number;
  secondary?: boolean;
}): ReactElement {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  const mine = myId !== undefined && session.user_id === myId;
  return (
    <View style={ui.block} testID={`rescue-row-${session.id}`}>
      <Text style={ui.body}>{mine ? t('rescue.yourRescue') : t('rescue.partnerRescue', { name: partnerName })}</Text>
      <Text style={ui.label}>{t('rescue.claimedAt', { time: slotText(session.slot_start_at, tz, i18n.language) })}</Text>
      <VerdictLine session={session} />
      {mine && (
        <CheckInPanel
          session={session}
          pactId={session.pact_id}
          tz={tz}
          weekStatus={weekStatus}
          myId={myId}
          now={now}
          secondary={secondary}
        />
      )}
      {!mine && canVerify(session, myId, now) && (
        <ActionButton
          label={t('rescue.openVerify')}
          onPress={() => router.push(`/verify/${encodeURIComponent(session.id)}`)}
          secondary
          testID={`rescue-row-verify-${session.id}`}
        />
      )}
    </View>
  );
}
