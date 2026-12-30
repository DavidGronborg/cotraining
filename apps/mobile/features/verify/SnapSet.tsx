// Screen 17's snap area in its static form (slice wp8-verify-screen-static): DESIGN-SYSTEM's `SnapStrip` without its
// viewer. It shows the manual path's empty state, a missed snap as a striped plate with a cross and its reason in words,
// and a counted snap that cannot be shown as "Couldn't load". It draws no image and no stand-in of one, and loads
// nothing (D6): the snap viewer (flip, blur, per-snap Report), the 5-minute media URL and re-proof are follow-ups behind
// the gate. A missed snap is never red (UX-SPEC 5 row 17): the plate uses border and ink tokens, never `danger-*`.
// Each slot is one accessible element with one spoken phrase; the state is said in text, never by colour alone.
// On the owner's own session (`own`) the area says what happened without the partner's "you decide" (rework round 2,
// F-M1): there `verify.ownSession` already says the partner decides.
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text, View } from 'react-native';

import { edgeSm, hairline, radius, space, themes } from '../../lib/tokens';
import { styles as ui } from '../auth/ui';
import { type SnapArea, type SnapSlot, snapMissedReasonKey } from './snaps';

const light = themes.light;
/** The stripes' offsets across the plate, on the `space` scale. */
const STRIPES = [space[2], space[4], space[6]] as const;

function MissedPlate(): ReactElement {
  return (
    <View style={[styles.plate, styles.missedPlate]} testID="verify-snap-plate-missed">
      {STRIPES.map((top) => (
        <View key={top} style={[styles.stripe, { top }]} />
      ))}
      <View style={[styles.cross, styles.crossA]} />
      <View style={[styles.cross, styles.crossB]} />
    </View>
  );
}

function Slot({ slot, n, total }: { slot: SnapSlot; n: number; total: number }): ReactElement {
  const { t } = useTranslation();
  const words =
    slot.kind === 'missed' ? [t('verify.snaps.missedMark'), t(snapMissedReasonKey(slot.reason))] : [t('verify.snaps.unavailable')];
  return (
    <View
      accessible
      accessibilityRole="text"
      accessibilityLabel={t('verify.snaps.slot', { n, total, state: words.join(' ') })}
      style={styles.slot}
      testID={`verify-snap-${n}`}
    >
      {slot.kind === 'missed' ? <MissedPlate /> : <View style={[styles.plate, styles.unavailablePlate]} />}
      {words.map((w) => (
        <Text key={w} style={ui.label}>
          {w}
        </Text>
      ))}
    </View>
  );
}

export function SnapSet({ area, name, own = false }: { area: SnapArea; name: string; own?: boolean }): ReactElement {
  const { t } = useTranslation();
  return (
    <View style={ui.block} testID="verify-snaps">
      <Text style={ui.label} accessibilityRole="header">
        {t('verify.snaps.title')}
      </Text>
      {area.kind === 'empty' ? (
        <Text style={ui.body} testID="verify-snaps-empty">
          {own
            ? t('verify.snaps.emptyOwn', { count: area.count, min: area.min, max: area.max })
            : t('verify.snaps.empty', { name, count: area.count, min: area.min, max: area.max })}
        </Text>
      ) : (
        <>
          {area.missed > 0 && (
            <Text style={ui.body} testID="verify-snaps-missed">
              {t(own ? 'verify.snaps.missedOwn' : 'verify.snaps.missed', { count: area.missed })}
            </Text>
          )}
          <View style={styles.row}>
            {area.slots.map((slot, i) => (
              <Slot key={i} slot={slot} n={i + 1} total={area.slots.length} />
            ))}
          </View>
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: space[2] },
  slot: { gap: space[1], maxWidth: space[9] },
  plate: {
    width: space[8],
    height: space[8],
    overflow: 'hidden',
    borderRadius: radius.panel,
    borderWidth: hairline,
    borderColor: light['border-strong'],
  },
  missedPlate: { backgroundColor: light['surface-sunken'] },
  unavailablePlate: { borderStyle: 'dashed' },
  stripe: {
    position: 'absolute',
    left: -space[4],
    width: space[9],
    height: edgeSm,
    backgroundColor: light['border-subtle'],
    transform: [{ rotate: '-45deg' }],
  },
  cross: {
    position: 'absolute',
    top: space[6] - edgeSm / 2,
    left: -space[1],
    width: space[8] + space[2],
    height: edgeSm,
    backgroundColor: light['ink-soft'],
  },
  crossA: { transform: [{ rotate: '45deg' }] },
  crossB: { transform: [{ rotate: '-45deg' }] },
});
