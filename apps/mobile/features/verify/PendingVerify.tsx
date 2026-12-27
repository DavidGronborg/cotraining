// Today's pending-verification item: each of my partner's submitted sessions waiting for my verdict, with a
// secondary Verify key that opens `/verify/<id>`. Secondary, never the primary key (AC-8.3 keeps Today's one primary
// key). The sessions come from `pendingForMe` (features/checkin/verdict.ts), which never lists my own. A rescue row of
// my partner's (`rescue_of` set, wp5-rescue-mobile) says it is a rescue.
import { useRouter } from 'expo-router';
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, View } from 'react-native';

import type { PlannedSession } from '../../lib/api/planning';
import { ActionButton, styles as ui } from '../auth/ui';
import { slotText } from '../plan/week';

export function PendingVerify({
  sessions,
  partnerName,
  tz,
}: {
  sessions: readonly PlannedSession[];
  partnerName: string;
  tz: string;
}): ReactElement | null {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  if (sessions.length === 0) return null;
  return (
    <View style={ui.block} testID="today-pending">
      <Text style={ui.body} accessibilityRole="header">
        {t('verify.pendingTitle')}
      </Text>
      {sessions.map((s) => (
        <View key={s.id} style={ui.block}>
          <Text style={ui.label}>
            {t(s.rescue_of != null ? 'rescue.pending' : 'verify.pending', {
              name: partnerName,
              time: slotText(s.slot_start_at, tz, i18n.language),
            })}
          </Text>
          <ActionButton
            label={t('verify.open')}
            onPress={() => router.push(`/verify/${encodeURIComponent(s.id)}`)}
            secondary
            testID={`today-verify-${s.id}`}
          />
        </View>
      ))}
    </View>
  );
}
