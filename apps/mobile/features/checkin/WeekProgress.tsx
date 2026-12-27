// A member's week against the weekly target: "<verified> of <target> approved this week", counting verified sessions
// (approved by the partner or automatically) and rescued ones, as week close does (W7 check-in-mobile decision 8, as
// amended by the W8 wp5-rescue-mobile decisions), and how many still wait for a verdict. The numbers come from the week answer by interpolation, never as literals.
// Its lines are one accessible element whose name joins them, so the name, the count and what waits read as one
// phrase (slice wp8-a11y-pass-1).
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
  const progress = target === null ? t('checkin.progressNoTarget', { verified }) : t('checkin.progress', { verified, target });
  const waits = waiting > 0 ? t('checkin.waiting', { count: waiting }) : null;
  const label = [name, progress, waits].filter((s): s is string => s !== undefined && s !== null).join(', ');
  return (
    <View style={ui.block} testID={`progress-${plan.user_id}`} accessible accessibilityRole="text" accessibilityLabel={label}>
      {name !== undefined && <Text style={ui.body}>{name}</Text>}
      <Text style={ui.label}>{progress}</Text>
      {waits !== null && <Text style={ui.label}>{waits}</Text>}
    </View>
  );
}
