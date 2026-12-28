// The day and time chips of a week being planned, in the pact's zone (W7 decisions 2 and 4). One slot per local
// day by construction (a day holds one minute), never more chosen days than the target: once the target is
// reached the other day chips are disabled and a tap on one does nothing. A day or a time already passed is
// disabled. A tap on an unchosen day chooses it at its first future time and shows its time chips; a tap on a
// chosen day shows its times; a second tap on the day shown unchooses it. Since wp8-a11y-pass-2 a day chip's spoken
// name is the day in full (weekdayLongText, with its time when chosen) while it shows the short form; a time chip's
// name is its HH:MM (W9 decisions 1 and 5).
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { theme } from '../../lib/theme';
import { styles as ui } from '../auth/ui';
import {
  canAddSlot,
  clockText,
  localToInstant,
  slotIsFuture,
  timeChoices,
  weekDays,
  weekdayLongText,
  weekdayText,
} from './week';

/** The chosen slots: a local day (`YYYY-MM-DD`) to its minute of the day. */
export type Choice = Record<string, number>;

export function Chip({
  label,
  name,
  selected,
  disabled,
  onPress,
  testID,
}: {
  label: string;
  /** The spoken name when it says more than the visible label (a day in full); it holds the label's weekday and
   * day number. */
  name?: string;
  selected: boolean;
  disabled: boolean;
  onPress: () => void;
  testID: string;
}): ReactElement {
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={name ?? label}
      accessibilityState={{ selected, disabled }}
      disabled={disabled}
      onPress={disabled ? undefined : onPress}
      testID={testID}
      style={[ui.chip, selected && ui.chipSelected, disabled && !selected && styles.off]}
    >
      <Text style={[ui.label, selected && ui.chipSelectedText]}>{label}</Text>
    </Pressable>
  );
}

export function SlotPicker({
  weekStart,
  tz,
  target,
  now,
  choice,
  onChange,
}: {
  weekStart: string;
  tz: string;
  target: number;
  now: number;
  choice: Choice;
  onChange: (next: Choice) => void;
}): ReactElement {
  const { t, i18n } = useTranslation();
  const [focus, setFocus] = useState<string | null>(null);
  const count = Object.keys(choice).length;
  const firstFuture = (day: string) => timeChoices().find((m) => slotIsFuture(localToInstant(day, m, tz), now));

  function pressDay(day: string) {
    if (day in choice) {
      if (focus === day) {
        const { [day]: _dropped, ...rest } = choice;
        onChange(rest);
        setFocus(null);
      } else {
        setFocus(day);
      }
      return;
    }
    const minute = firstFuture(day);
    if (!canAddSlot(count, target) || minute === undefined) return;
    onChange({ ...choice, [day]: minute });
    setFocus(day);
  }

  const shown = focus !== null && focus in choice ? focus : null;
  return (
    <View style={ui.block}>
      <Text style={ui.label}>{t('plan.pickDay')}</Text>
      <View style={styles.wrap}>
        {weekDays(weekStart).map((day) => {
          const chosen = day in choice;
          const disabled = !chosen && (!canAddSlot(count, target) || firstFuture(day) === undefined);
          const time = chosen ? ` ${clockText(choice[day])}` : '';
          const label = `${weekdayText(day, i18n.language)}${time}`;
          const name = `${weekdayLongText(day, i18n.language)}${time}`;
          return (
            <Chip
              key={day}
              label={label}
              name={name}
              selected={chosen}
              disabled={disabled}
              onPress={() => pressDay(day)}
              testID={`plan-day-${day}`}
            />
          );
        })}
      </View>
      {shown !== null && (
        <View style={ui.block}>
          <Text style={ui.label}>{t('plan.pickTime')}</Text>
          <ScrollView horizontal contentContainerStyle={styles.row}>
            {timeChoices().map((minute) => (
              <Chip
                key={minute}
                label={clockText(minute)}
                selected={choice[shown] === minute}
                disabled={!slotIsFuture(localToInstant(shown, minute, tz), now)}
                onPress={() => onChange({ ...choice, [shown]: minute })}
                testID={`plan-time-${minute}`}
              />
            ))}
          </ScrollView>
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: theme.space.s },
  row: { flexDirection: 'row', gap: theme.space.s },
  off: { borderColor: theme.color.ground },
});
