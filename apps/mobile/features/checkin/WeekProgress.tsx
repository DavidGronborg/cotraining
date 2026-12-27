// A member's week against the weekly target: "<verified> of <target> approved this week", counting verified sessions
// (approved by the partner or automatically) and rescued ones, as week close does (W7 check-in-mobile decision 8, as
// amended by the W8 wp5-rescue-mobile decisions), and how many still wait for a verdict. The numbers come from the week answer by interpolation, never as literals.
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { Text, View } from 'react-native';

import type { MemberPlan, PlannedSession } from '../../lib/api/planning';
import { styles as ui } from '../auth/ui';
import { weekProgress } from './verdict';

/** `rescues` is the week's rescue rows (`week.rescues`): a submitted rescue of this member's miss waits too. */
export function WeekProgress({
  plan,
  name,
  rescues,
}: {
  plan: MemberPlan;
  name?: string;
  rescues?: readonly PlannedSession[];
}): ReactElement {
  const { t } = useTranslation();
  const { verified, waiting, target } = weekProgress(plan, rescues);
  return (
    <View style={ui.block} testID={`progress-${plan.user_id}`}>
      {name !== undefined && <Text style={ui.body}>{name}</Text>}
      <Text style={ui.label}>
        {target === null ? t('checkin.progressNoTarget', { verified }) : t('checkin.progress', { verified, target })}
      </Text>
      {waiting > 0 && <Text style={ui.label}>{t('checkin.waiting', { count: waiting })}</Text>}
    </View>
  );
}
