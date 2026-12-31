// Screen 9, the live session (UX-SPEC 4, 5 row 9, 7), on the server's live camera session. Reading order: the time,
// big ("25 min", and "of about 45 min" when this screen started it), the strip, three dashed slots with "Snaps will
// appear here" (never how many are left or when: non-goal 12), then End session, disabled with "Ends unlock at 15
// min." below `session_min_minutes`.
//
// The camera-live pill is mounted only by the root layout (apps/mobile/AGENTS.md): this screen only sets the live
// store. It starts the store and sets the indicator to `off` at once, because no camera is armed in this slice (W15a
// decision 9; UX-SPEC 5 row 9 says "Camera live" only once the camera is truly armed): the pill never claims a camera
// that is not on, and the line under the strip says the camera is unavailable. wp4-capture-lib / wp4-mobile-snapnow arm
// the camera, set `live`, drive screen 10 (MomentCue) and fill the strip. The store ends when the End is sent
// (EndSend), not when this screen unmounts: a live session keeps its pill on every route (AC-4.11).
import { type ReactElement, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text, View } from 'react-native';

import type { PlannedSession } from '../../lib/api/planning';
import { useLiveStore } from '../../lib/live/live-store';
import { space, themes, type } from '../../lib/tokens';
import { ActionButton, styles as ui } from '../auth/ui';
import { SESSION_MIN_MINUTES } from '../checkin/rules';
import { elapsedMinutes } from '../checkin/verdict';
import { SNAPS_PER_SESSION_MAX } from '../pact/rules';
import { canEndAt } from './view';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

/** The strip's empty slots: as many as a session can take, so the count says nothing about the draw. */
const SLOTS = Array.from({ length: SNAPS_PER_SESSION_MAX }, (_, i) => i);

export function LiveSession({
  session,
  plannedMinutes,
  now,
  onEnd,
}: {
  session: PlannedSession;
  /** The length the owner planned on this screen; null when the screen opened on a session already live. */
  plannedMinutes: number | null;
  now: number;
  onEnd: () => void;
}): ReactElement {
  const { t } = useTranslation();

  useEffect(() => {
    const store = useLiveStore.getState();
    store.startLive();
    store.setIndicator('off');
  }, []);

  const elapsed = elapsedMinutes(session, now);
  const endable = canEndAt(session, now);

  return (
    <View style={ui.block} testID="session-live">
      <Text style={styles.time} testID="session-live-elapsed">
        {t('session.live.elapsed', { minutes: elapsed })}
      </Text>
      {plannedMinutes !== null && <Text style={ui.label}>{t('session.live.of', { minutes: plannedMinutes })}</Text>}
      {/* The empty slots are drawing only: the line under them says what they are. */}
      <View
        style={styles.strip}
        accessibilityElementsHidden
        importantForAccessibility="no-hide-descendants"
        testID="session-live-strip"
      >
        {SLOTS.map((i) => (
          <View key={i} style={styles.slot} />
        ))}
      </View>
      <Text style={ui.label}>{t('session.live.strip')}</Text>
      <Text style={ui.label}>{t('session.live.cameraOff')}</Text>
      {!endable && (
        <Text style={ui.label} testID="session-live-ends-unlock">
          {t('session.live.endsUnlock', { minutes: SESSION_MIN_MINUTES })}
        </Text>
      )}
      <ActionButton label={t('session.live.end')} disabled={!endable} onPress={onEnd} secondary testID="session-live-end" />
    </View>
  );
}

const styles = StyleSheet.create({
  time: { fontSize: type.step6, fontWeight: '700', color: c.ink },
  strip: { flexDirection: 'row', gap: space[2] },
  slot: {
    width: space[7],
    height: space[7],
    borderRadius: space[2],
    borderWidth: 1,
    borderStyle: 'dashed',
    borderColor: c['ink-soft'],
  },
});
