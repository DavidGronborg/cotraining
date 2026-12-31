// The camera session (`/session/[session]`, W15a, wp4-mobile-start-live): screens 7 (pre-start and the consent sheet),
// 8 (camera needed), 9 (live), 10 (the cue, mounted by the capture slice) and 14 (end and send) as phases of one routed
// screen (W15a decision 7; W8 decision 1), against the Start API. The route exists only with a pact (`hasPact` in
// app/_layout.tsx, AC-8.5); Plan week's and Today's check-in panel links to it beside the manual Start, which stays as
// it is (cotraining-D8).
//
// Pre-start: the slot and a planned length (the server draws the moments in it); "Start with camera" opens the consent
// sheet, inline, never a Modal. Its Start key asks the camera permission first (the port, features/session/
// permission.ts): not granted goes to screen 8, which never offers a way to start without the camera. Granted, the
// Start carries the planned length and the sheet's text version and locale; the server draws the moments, keeps them to
// itself and answers the session view, so the app never learns a moment, its time or a count (W12a decisions 1, 2, 5,
// 8). A refusal says UX-SPEC 5 row 7's words. Live: screen 9 (LiveSession). End: the landed End, then screen 14.
//
// States: a skeleton while loading; my profile unread says so with Retry; offline, an error or a session that is not
// there says so with Retry or a key to Today; a session that cannot be started with the camera here says why. Snap
// capture itself, the permission adapter and the cue's trigger are the named follow-ups wp4-capture-lib and
// wp4-mobile-snapnow. Until that adapter is mounted, the screen says plainly that camera sessions are not in this app
// yet and points at the manual Start, instead of a camera step with untrue copy (round-1 review, F-M3). A camera
// session the server no longer holds live ends the live store, so the pill never outlives it (F-m1).
import { useLocalSearchParams, useRouter } from 'expo-router';
import { type ReactElement, type ReactNode, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { ScreenHeader } from '../../components/ScreenHeader';
import { checkinErrorKind } from '../../lib/api/checkin';
import type { PlannedSession } from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import type { Locale } from '../../lib/i18n';
import { useLiveStore } from '../../lib/live/live-store';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { useSessionById } from '../checkin/queries';
import { minutesOf } from '../checkin/verdict';
import { sides, useCurrentPact } from '../pact/queries';
import { Skeleton } from '../pact/Skeleton';
import { useNow } from '../plan/useNow';
import { clockText, localMinuteOf } from '../plan/week';
import { CameraNeeded } from './CameraNeeded';
import { ConsentSheet } from './ConsentSheet';
import { type EndState, EndSend } from './EndSend';
import { LiveSession } from './LiveSession';
import { useCameraPermission } from './permission';
import { useCameraStart, useEndSession } from './queries';
import { PLANNED_MINUTES_DEFAULT, PLANNED_MINUTES_OPTIONS } from './rules';
import { openingFor, phaseOf, type Step, startRefusalCopyKey, type Unavailable } from './view';

function Shell({ children }: { children: ReactNode }): ReactElement {
  const { t } = useTranslation();
  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('session.title')} underChrome />
      <ScrollView contentContainerStyle={styles.content} testID="session">
        {children}
      </ScrollView>
    </View>
  );
}

function Radio({ label, checked, onPress, testID }: { label: string; checked: boolean; onPress: () => void; testID: string }) {
  return (
    <Pressable
      accessibilityRole="radio"
      accessibilityLabel={label}
      accessibilityState={{ checked }}
      onPress={onPress}
      style={ui.checkRow}
      testID={testID}
    >
      <View style={[ui.box, styles.round, checked && ui.boxChecked]} />
      <Text style={[ui.body, ui.shrink]}>{label}</Text>
    </Pressable>
  );
}

const UNAVAILABLE_KEY = {
  'other-day': 'session.otherDay',
  'not-startable': 'session.notStartable',
} as const;

function UnavailableLine({ why, session, tz }: { why: Unavailable; session: PlannedSession; tz: string }): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  return (
    <View style={ui.block} testID={`session-unavailable-${why}`}>
      <Text style={ui.body}>
        {why === 'not-yet'
          ? t('checkin.notYet', { time: clockText(localMinuteOf(session.slot_start_at, tz)) })
          : t(UNAVAILABLE_KEY[why])}
      </Text>
      <ActionButton label={t('session.backToday')} onPress={() => router.replace('/')} secondary testID="session-today" />
    </View>
  );
}

/** Camera sessions are not in this app yet: the manual Start on Plan week and Today is the way (F-M3). */
function NoCameraLine(): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  return (
    <View style={ui.block} testID="session-no-camera">
      <Text style={ui.body}>{t('session.noCamera')}</Text>
      <ActionButton label={t('session.backToday')} onPress={() => router.replace('/')} secondary testID="session-today" />
    </View>
  );
}

/** The phases of my session once it is read (see the file head). */
function Flow({ session, myId, tz, partnerName }: { session: PlannedSession; myId: string; tz: string; partnerName: string }) {
  const { t } = useTranslation();
  const now = useNow();
  const permission = useCameraPermission();
  const start = useCameraStart(session.pact_id);
  const end = useEndSession(session.pact_id);
  const [step, setStep] = useState<Step>(null);
  const [planned, setPlanned] = useState(PLANNED_MINUTES_DEFAULT);
  const [startedWith, setStartedWith] = useState<number | null>(null);
  // One camera Start per press (F-m11): set before the permission read, cleared when the Start settles or is not sent.
  const startingRef = useRef(false);
  const [starting, setStarting] = useState(false);
  const setStartingBoth = (value: boolean) => {
    startingRef.current = value;
    setStarting(value);
  };

  const opening = openingFor(session, myId, now, tz);
  const phase = phaseOf(opening, step);

  // My camera session that the server no longer holds live (ended elsewhere, missed, disputed): the pill goes (F-m1).
  const cameraOver = session.user_id === myId && session.check_in_mode === 'camera' && session.status !== 'live';
  useEffect(() => {
    if (cameraOver && useLiveStore.getState().status === 'live') useLiveStore.getState().endLive();
  }, [cameraOver]);

  const begin = async (locale: Locale) => {
    if (startingRef.current || start.isPending) return;
    setStartingBoth(true);
    start.reset();
    // AC-9.5: the camera permission comes before the Start, and a session cannot start without it.
    let status;
    try {
      status = await permission.status();
    } catch (err) {
      setStartingBoth(false);
      throw err;
    }
    if (status !== 'granted') {
      setStartingBoth(false);
      setStep('camera-needed');
      return;
    }
    start.start(session.id, planned, {
      locale,
      onSuccess: () => {
        setStartedWith(planned);
        setStep(null);
      },
      onSettled: () => setStartingBoth(false),
    });
  };
  const finish = () => {
    setStep('ending');
    end.mutate({ sessionId: session.id });
  };

  // No camera adapter yet (W15a decision 8): before a Start, say so plainly and point at the manual Start (F-M3).
  if (!permission.available && (phase === 'pre-start' || phase === 'consent' || phase === 'camera-needed')) {
    return <NoCameraLine />;
  }

  switch (phase) {
    case 'unavailable':
      return opening.phase === 'unavailable' ? <UnavailableLine why={opening.why} session={session} tz={tz} /> : null;
    case 'consent':
      return (
        <ConsentSheet
          partnerName={partnerName}
          busy={starting || start.isPending}
          error={start.error == null ? null : t(startRefusalCopyKey(checkinErrorKind(start.error)))}
          onStart={(locale) => void begin(locale)}
          onBack={() => {
            start.reset();
            setStep(null);
          }}
        />
      );
    case 'camera-needed':
      return <CameraNeeded onGranted={() => setStep('consent')} onBack={() => setStep(null)} />;
    case 'live':
      return <LiveSession session={session} plannedMinutes={startedWith} now={now} onEnd={finish} />;
    case 'ending':
    case 'ended': {
      const answered = end.data ?? (phase === 'ended' ? session : undefined);
      const state: EndState = end.isPending ? 'sending' : end.isError ? 'error' : answered !== undefined ? 'sent' : 'sending';
      return (
        <EndSend
          state={state}
          minutes={answered === undefined ? null : minutesOf(answered)}
          onRetry={() => end.mutate({ sessionId: session.id })}
        />
      );
    }
    default:
      return (
        <View style={ui.block} testID="session-pre-start">
          <Text style={ui.body}>
            {t('session.slot', { label: session.label, time: clockText(localMinuteOf(session.slot_start_at, tz)) })}
          </Text>
          <Text style={ui.label}>{t('session.plannedLabel')}</Text>
          <View accessibilityRole="radiogroup" accessibilityLabel={t('session.plannedLabel')}>
            {PLANNED_MINUTES_OPTIONS.map((minutes) => (
              <Radio
                key={minutes}
                label={t('session.plannedOption', { minutes })}
                checked={planned === minutes}
                onPress={() => setPlanned(minutes)}
                testID={`session-planned-${minutes}`}
              />
            ))}
          </View>
          <ActionButton label={t('session.startCamera')} onPress={() => setStep('consent')} testID="session-start-camera" />
        </View>
      );
  }
}

export default function SessionScreen(): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  const params = useLocalSearchParams<{ session?: string | string[] }>();
  const sessionId = Array.isArray(params.session) ? params.session[0] : params.session;
  const me = useSession((s) => s.me);
  const loadMe = useSession((s) => s.loadMe);
  const pact = useCurrentPact().pact;
  const query = useSessionById(sessionId, me !== null);

  if (me === null) {
    return (
      <Shell>
        <View style={ui.block} testID="session-me-unknown">
          <ErrorText>{t('pactTerms.meUnknown')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void loadMe()} secondary />
        </View>
      </Shell>
    );
  }
  if (query.isPending) {
    return (
      <Shell>
        <View testID="session-loading">
          <Skeleton label={t('loading')} variant="card" />
        </View>
      </Shell>
    );
  }
  if (query.data === undefined) {
    const kind = checkinErrorKind(query.error);
    if (kind === 'not-found') {
      return (
        <Shell>
          <View style={ui.block} testID="session-not-found">
            <Text style={ui.body}>{t('session.notFound')}</Text>
            <ActionButton label={t('session.backToday')} onPress={() => router.replace('/')} secondary />
          </View>
        </Shell>
      );
    }
    const offline = kind === 'network';
    return (
      <Shell>
        <View style={ui.block} testID={offline ? 'session-offline' : 'session-load-error'}>
          <ErrorText>{t(offline ? 'session.offline' : 'session.loadError')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void query.refetch()} secondary />
        </View>
      </Shell>
    );
  }

  const tz = pact?.timezone ?? me.timezone ?? 'UTC';
  const partnerName = (pact ? sides(pact, me.id).partner?.display_name : undefined) ?? t('today.partner');
  return (
    <Shell>
      <Flow session={query.data} myId={me.id} tz={tz} partnerName={partnerName} />
    </Shell>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
  round: { borderRadius: theme.space.l },
});
