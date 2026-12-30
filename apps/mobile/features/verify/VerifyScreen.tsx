// Screen 17 for a manual session (`/verify/[session]`, cotraining-D8): my partner checked in by hand, with no snaps,
// and I decide. The route exists only with a pact (`hasPact` in app/_layout.tsx, AC-8.5); it is reached from Today's
// pending item and from my partner's submitted row on Plan week.
//
// It shows what the API returns: the label, the planned time, the actual start and end, the minutes, the snap area,
// the state, a dispute reason when there is one, and while the session waits, when it approves itself. A rescue row
// (`rescue_of` set, wp5-rescue-mobile) has no label by contract, so it reads as a rescue of a missed session. Approve and
// Dispute are offered only through `canVerify` (features/checkin/verdict.ts): never on my own session, which reads
// as my own and offers nothing (AC-5.1; W7 check-in-mobile decision 5), never without my profile. Dispute opens a
// reason field inline (no sheet, no Modal: the camera-live pill stays visible; W7 check-in-mobile decision 2), and
// Send dispute sends only through `canSendDispute`: a blank reason sends nothing and says a reason is required.
//
// States per UX-SPEC 5: a skeleton while loading; offline or an error with nothing cached says so with Retry; a
// session that is not there (or not mine to see, one 404) says so with a key to Today; a failed refresh over a
// cached session keeps it with "Couldn't refresh" and the time; my profile unread says so with Retry and no keys.
// The already-verified conflict: a verdict refused because the session moved on (decided, auto-approved, closed)
// says it is already decided, and the session is read again so its state shows (W7 check-in-mobile decision 9).
// Confirmations are inline text in a polite live region, never a toast, sheet or Modal.
// Since W10 (wp9-report-block-admin, screen 23) my partner's checked-in session offers Report, inline: never on my own
// session, never before a check-in (`started_at`). Block lives on the pact profile (plan decision D6).
// Since W12b (wp8-verify-screen-static) "no snaps" shows in the snap area (`SnapSet`), drawn from the session's
// `snap_count` (features/verify/snaps.ts); it loads no image and nothing captures (D6). The snap viewer, the 5-minute
// media URL and re-proof are the follow-ups behind the gate. On my own session the area leaves out "you decide".
import { useLocalSearchParams, useRouter } from 'expo-router';
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { ScreenHeader } from '../../components/ScreenHeader';
import { type CheckinErrorKind, checkinErrorKind } from '../../lib/api/checkin';
import type { PlannedSession } from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, Field, styles as ui } from '../auth/ui';
import { useApproveSession, useDisputeSession, useSessionById } from '../checkin/queries';
import { checkinRefusalKey } from '../checkin/refusal';
import { DISPUTE_REASON_MAX_CHARS } from '../checkin/rules';
import { autoApproveAt, canSendDispute, canVerify, minutesOf, verdictOf } from '../checkin/verdict';
import { VerdictLine } from '../checkin/VerdictLine';
import { sides, useCurrentPact } from '../pact/queries';
import { Skeleton } from '../pact/Skeleton';
import { ReportPanel } from '../report/ReportPanel';
import { useNow } from '../plan/useNow';
import { slotText } from '../plan/week';
import { SnapSet } from './SnapSet';
import { snapAreaOf } from './snaps';

/** The refusals that mean the session moved on before my verdict landed: it is already decided. */
const DECIDED: readonly CheckinErrorKind[] = ['illegal_transition', 'terminal_state', 'window_closed'];

function Shell({ children }: { children: ReactElement | ReactElement[] }): ReactElement {
  const { t } = useTranslation();
  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('verify.title')} underChrome />
      <View style={styles.content}>{children}</View>
    </View>
  );
}

function Verdict({ session, myId, now }: { session: PlannedSession; myId: string; now: number }): ReactElement {
  const { t } = useTranslation();
  const approve = useApproveSession(session.pact_id);
  const dispute = useDisputeSession(session.pact_id);
  const [disputing, setDisputing] = useState(false);
  const [reason, setReason] = useState('');
  const [missing, setMissing] = useState(false);
  const [done, setDone] = useState<'approved' | 'disputed' | null>(null);

  const error = approve.error ?? dispute.error;
  const kind = error === null ? null : checkinErrorKind(error);
  const open = done === null && canVerify(session, myId, now);
  // iOS has no live region: the confirmation is spoken when it appears (slice wp8-a11y-pass-1).
  useAnnounce(done === null ? null : t(done === 'approved' ? 'verify.done.approved' : 'verify.done.disputed'));

  function send() {
    if (!canSendDispute(reason)) {
      setMissing(true);
      return;
    }
    setMissing(false);
    approve.reset();
    dispute.mutate({ sessionId: session.id, reason: reason.trim() }, { onSuccess: () => setDone('disputed') });
  }

  return (
    <View style={ui.block}>
      {open && !disputing && (
        <View style={styles.wrap}>
          <ActionButton
            label={t('verify.approve')}
            busy={approve.isPending}
            onPress={() => {
              dispute.reset();
              approve.mutate({ sessionId: session.id }, { onSuccess: () => setDone('approved') });
            }}
            testID="verify-approve"
          />
          <ActionButton
            label={t('verify.dispute')}
            onPress={() => {
              approve.reset();
              setDisputing(true);
            }}
            secondary
            testID="verify-dispute"
          />
        </View>
      )}
      {open && disputing && (
        <View style={ui.block} testID="verify-dispute-form">
          <Field
            label={t('verify.reasonLabel')}
            value={reason}
            onChangeText={(v) => {
              setReason(v);
              if (missing && canSendDispute(v)) setMissing(false);
            }}
            maxLength={DISPUTE_REASON_MAX_CHARS}
            multiline
            testID="verify-reason"
          />
          {missing && <ErrorText>{t('verify.reasonRequired')}</ErrorText>}
          <View style={styles.wrap}>
            <ActionButton label={t('verify.sendDispute')} busy={dispute.isPending} onPress={send} testID="verify-send-dispute" />
            <ActionButton
              label={t('verify.cancel')}
              onPress={() => {
                setDisputing(false);
                setMissing(false);
              }}
              secondary
              testID="verify-cancel"
            />
          </View>
        </View>
      )}
      {done !== null && (
        <Text style={ui.label} accessibilityLiveRegion="polite" testID="verify-done">
          {t(done === 'approved' ? 'verify.done.approved' : 'verify.done.disputed')}
        </Text>
      )}
      {kind !== null &&
        (DECIDED.includes(kind) ? (
          <ErrorText>{t('verify.alreadyDecided')}</ErrorText>
        ) : (
          <ErrorText>{t(checkinRefusalKey(kind))}</ErrorText>
        ))}
    </View>
  );
}

export default function VerifyScreen(): ReactElement {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  const params = useLocalSearchParams<{ session?: string | string[] }>();
  const sessionId = Array.isArray(params.session) ? params.session[0] : params.session;
  const me = useSession((s) => s.me);
  const loadMe = useSession((s) => s.loadMe);
  const now = useNow();
  const pact = useCurrentPact().pact;
  const query = useSessionById(sessionId, me !== null);

  // Without my profile the screen cannot tell my session from my partner's: it says so and offers no verdict (RT1).
  if (me === null) {
    return (
      <Shell>
        <View style={ui.block} testID="verify-me-unknown">
          <ErrorText>{t('pactTerms.meUnknown')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void loadMe()} secondary />
        </View>
      </Shell>
    );
  }
  if (query.isPending) {
    return (
      <Shell>
        <View testID="verify-loading">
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
          <View style={ui.block} testID="verify-not-found">
            <Text style={ui.body}>{t('verify.notFound')}</Text>
            <ActionButton label={t('verify.backToday')} onPress={() => router.replace('/')} secondary />
          </View>
        </Shell>
      );
    }
    const offline = kind === 'network';
    return (
      <Shell>
        <View style={ui.block} testID={offline ? 'verify-offline' : 'verify-error'}>
          <ErrorText>{t(offline ? 'verify.offline' : 'verify.loadError')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void query.refetch()} secondary />
        </View>
      </Shell>
    );
  }

  const session = query.data;
  const tz = pact?.timezone ?? me.timezone ?? 'UTC';
  const at = (iso: string) => slotText(iso, tz, i18n.language);
  const own = session.user_id === me.id;
  const ownerName = own
    ? (me.display_name ?? t('cast.you'))
    : ((pact ? sides(pact, me.id).partner?.display_name : undefined) ?? t('today.partner'));
  const minutes = minutesOf(session);
  const approvesAt = verdictOf(session) === 'submitted' ? autoApproveAt(session) : null;
  const time = new Date(query.dataUpdatedAt).toLocaleTimeString(i18n.language, { hour: '2-digit', minute: '2-digit' });

  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('verify.title')} underChrome />
      <ScrollView contentContainerStyle={styles.content} testID="verify">
        {own ? (
          <Text style={ui.body} testID="verify-own">
            {t('verify.ownSession')}
          </Text>
        ) : (
          <Text style={ui.body}>{t('verify.lead', { name: ownerName })}</Text>
        )}
        <SnapSet area={snapAreaOf(session)} name={ownerName} own={own} />
        <View style={ui.block}>
          <Text style={ui.body}>{session.rescue_of != null ? t('rescue.verifyBody') : session.label}</Text>
          <Text style={ui.label}>{t('verify.planned', { time: at(session.slot_start_at) })}</Text>
          <Text style={ui.label}>
            {session.started_at != null ? t('verify.started', { time: at(session.started_at) }) : t('verify.notStarted')}
          </Text>
          <Text style={ui.label}>
            {session.ended_at != null ? t('verify.ended', { time: at(session.ended_at) }) : t('verify.notEnded')}
          </Text>
          {minutes !== null && (
            <Text style={ui.label} testID="verify-minutes">
              {t('verify.minutes', { count: minutes })}
            </Text>
          )}
        </View>
        <VerdictLine session={session} />
        {approvesAt !== null && <Text style={ui.label}>{t('verify.autoApproves', { time: at(approvesAt) })}</Text>}
        <Verdict key={session.id} session={session} myId={me.id} now={now} />
        {!own && session.started_at != null && (
          <ReportPanel key={`report-${session.id}`} targetKind="session" targetId={session.id} name={ownerName} />
        )}
        {query.isError && (
          <View style={ui.block} testID="verify-stale">
            <ErrorText>{t('today.refreshError')}</ErrorText>
            <Text style={ui.label}>{t('today.lastUpdated', { time })}</Text>
            <ActionButton label={t('retry')} onPress={() => void query.refetch()} secondary />
          </View>
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: theme.space.s },
});
