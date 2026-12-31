// The owner's manual check-in on one of my sessions of a locked week (cotraining-D8), inline on its Plan week row:
// no route, no sheet and no Modal, so the camera-live pill stays visible (it is mounted by the root layout only).
//
// From the slot start until the day end: Start session, with "no photo" (the partner decides afterwards) and, for a
// disputed session, its one re-proof. Before the slot: when it can start. While live: since when, the minutes so
// far, when it ends by itself, and below the minimum a warning that ending now counts as missed; then End session,
// which asks nothing more (UX-SPEC 9 confirms only destructive actions). The answer is the submitted session: there
// is no photo step. A refusal shows its plain words. Past live, the row's verdict line says the state.
// The rules are features/checkin/verdict.ts; the server stays the authority (`too_early`, `window_closed`).
// The confirmation of an accepted command ("Session started", "Session ended") holds only until the session's status
// moves on, so it does not stay for the whole session and never hides a later re-proof's Start (round-2 review, RT4).
// Today mounts the panel too, for a session still live in a week that has rolled over (Plan week shows only this week
// and the next): there its keys are `secondary`, so Today keeps its one primary key (round-2 review, RT1).
// Since W15a (wp4-mobile-start-live) a startable session that is not a re-proof also offers "Start with camera", a
// secondary key into the camera session (`/session/<id>`, screens 7 to 10 and 14) below the manual Start, which is
// unchanged; a re-proof is always manual (W12a decision 6). The key shows only when a camera adapter is mounted
// (features/session/permission.ts): until wp4-capture-lib supplies one, a device sees the manual Start alone (round-1
// review, F-M3). Ending a camera session here also ends the live store, so the pill does not outlive it (F-m1).
import { useRouter } from 'expo-router';
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { checkinErrorKind } from '../../lib/api/checkin';
import type { PlannedSession } from '../../lib/api/planning';
import { useLiveStore } from '../../lib/live/live-store';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { clockText, localMinuteOf } from '../plan/week';
import { useCameraPermission } from '../session/permission';
import { useEndSession, useStartSession } from './queries';
import { checkinRefusalKey } from './refusal';
import { SESSION_MAX_HOURS, SESSION_MIN_MINUTES } from './rules';
import { autoEndAt, canEnd, canStart, elapsedMinutes, isBeforeSlot } from './verdict';

export type CheckInPanelProps = {
  session: PlannedSession;
  pactId: string;
  tz: string;
  weekStatus: string;
  myId: string | undefined;
  now: number;
  /** Render Start and End as secondary keys (Today, which keeps one primary key; AC-8.3). */
  secondary?: boolean;
};

export function CheckInPanel({
  session,
  pactId,
  tz,
  weekStatus,
  myId,
  now,
  secondary = false,
}: CheckInPanelProps): ReactElement | null {
  const { t } = useTranslation();
  const router = useRouter();
  const start = useStartSession(pactId);
  const end = useEndSession(pactId);
  const camera = useCameraPermission();
  // Which command was accepted, and the status the session had when it was sent: the confirmation lasts while the
  // session still shows that status (the refetch has not landed yet), and goes once the status moves on.
  const [accepted, setAccepted] = useState<{ kind: 'started' | 'ended'; from: string } | null>(null);
  const done = accepted !== null && accepted.from === session.status ? accepted.kind : null;
  // iOS has no live region: the confirmation is spoken when it appears (slice wp8-a11y-pass-1).
  useAnnounce(done === null ? null : t(done === 'started' ? 'checkin.started' : 'checkin.ended'));

  const time = (iso: string) => clockText(localMinuteOf(iso, tz));

  // Once a command is accepted its key goes at once, before the week's refetch brings the new status.
  const startable = done !== 'started' && canStart(session, myId, weekStatus, now, tz);
  const endable = done !== 'ended' && canEnd(session, myId);
  const waiting = weekStatus === 'locked' && isBeforeSlot(session, myId, now);
  const error = start.error ?? end.error;

  if (!startable && !endable && !waiting && done === null && error === null) return null;

  const elapsed = elapsedMinutes(session, now);
  const until = autoEndAt(session, SESSION_MAX_HOURS);

  return (
    <View style={ui.block} testID={`checkin-panel-${session.id}`}>
      {waiting && <Text style={ui.label}>{t('checkin.notYet', { time: time(session.slot_start_at) })}</Text>}
      {startable && (
        <>
          {session.status === 'disputed' && <Text style={ui.label}>{t('checkin.reproof')}</Text>}
          <Text style={ui.label}>{t('checkin.noPhoto')}</Text>
          <ActionButton
            label={t('checkin.start')}
            busy={start.isPending}
            secondary={secondary}
            onPress={() => {
              end.reset();
              const from = session.status;
              start.mutate({ sessionId: session.id }, { onSuccess: () => setAccepted({ kind: 'started', from }) });
            }}
            testID={`checkin-start-${session.id}`}
          />
          {camera.available && session.status !== 'disputed' && (
            <ActionButton
              label={t('session.startCamera')}
              secondary
              onPress={() => router.push(`/session/${encodeURIComponent(session.id)}`)}
              testID={`checkin-start-camera-${session.id}`}
            />
          )}
        </>
      )}
      {endable && (
        <>
          {session.started_at != null && <Text style={ui.body}>{t('checkin.running', { time: time(session.started_at) })}</Text>}
          <Text style={ui.label}>{t('checkin.elapsed', { count: elapsed })}</Text>
          {until !== null && <Text style={ui.label}>{t('checkin.runningUntil', { time: time(until) })}</Text>}
          {elapsed < SESSION_MIN_MINUTES && (
            <Text style={styles.warn} testID={`checkin-under-minimum-${session.id}`}>
              {t('checkin.underMinimum', { count: SESSION_MIN_MINUTES })}
            </Text>
          )}
          <ActionButton
            label={t('checkin.end')}
            busy={end.isPending}
            secondary={secondary}
            onPress={() => {
              start.reset();
              const from = session.status;
              const cameraSession = session.check_in_mode === 'camera';
              end.mutate(
                { sessionId: session.id },
                {
                  onSuccess: () => {
                    if (cameraSession) useLiveStore.getState().endLive();
                    setAccepted({ kind: 'ended', from });
                  },
                },
              );
            }}
            testID={`checkin-end-${session.id}`}
          />
        </>
      )}
      {done !== null && (
        <Text style={ui.label} accessibilityLiveRegion="polite" testID={`checkin-done-${session.id}`}>
          {t(done === 'started' ? 'checkin.started' : 'checkin.ended')}
        </Text>
      )}
      {error !== null && <ErrorText>{t(checkinRefusalKey(checkinErrorKind(error)))}</ErrorText>}
    </View>
  );
}

// The below-minimum warning is the one line of the panel that changes what End means (ending now counts as missed),
// so it reads at body size and bold in ink, never as one more label (round-2 review, RT3). Ink on the page is a
// tested contrast pair; no new colour.
const styles = StyleSheet.create({
  warn: { fontSize: theme.font.body, fontWeight: '700', color: theme.color.ink },
});
