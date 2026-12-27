// Today's rescue offer (screen 19's entry, SPEC AC-5.5): each of my partner's missed sessions open to my claim, with
// a secondary Rescue key that opens `/rescue/<id>`. Secondary, never the primary key (AC-8.3 keeps Today's one primary
// key). The sessions come from `openOffersForMe` (features/rescue/rescue.ts), which never lists my own miss and none
// of a week whose allowance is used. The pattern of features/verify/PendingVerify.tsx.
import { useRouter } from 'expo-router';
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, View } from 'react-native';

import type { PlannedSession } from '../../lib/api/planning';
import { ActionButton, styles as ui } from '../auth/ui';
import { slotText } from '../plan/week';

export function RescueOffers({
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
    <View style={ui.block} testID="today-rescue-offers">
      <Text style={ui.body} accessibilityRole="header">
        {t('rescue.offersTitle')}
      </Text>
      {sessions.map((s) => (
        <View key={s.id} style={ui.block}>
          <Text style={ui.label}>{t('rescue.offer', { name: partnerName, time: slotText(s.slot_start_at, tz, i18n.language) })}</Text>
          <ActionButton
            label={t('rescue.open')}
            onPress={() => router.push(`/rescue/${encodeURIComponent(s.id)}`)}
            secondary
            testID={`today-rescue-${s.id}`}
          />
        </View>
      ))}
    </View>
  );
}
