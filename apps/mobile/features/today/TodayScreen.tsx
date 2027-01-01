// Screen 5, Today (`/`). With no pact the only content is the invite path (AC-8.5): one heading, one line and
// one key to `/invite`, nothing of a pact. With a pact: both people (Cast), the streak chip once the pact is
// active (the server's `streak_state`, a link to `/streak`, since wp6-streak-recap-mobile; TodayStreak), the link to
// the pair chat once there is a partner (`/chat`, screen 16, since wp4b-mobile-chat; ChatLink), the link to the
// partner live view in an active pact with a partner (`/partner`, screen 15, since wp4-mobile-live-client; LiveLink) and the
// one primary key that is owed (AC-8.3): Sign the terms, Share invite, or none; and the Plan your week key to `/plan`
// once the pact is active. Since wp5-manual-checkin-mobile an active pact also reads this week and the week before
// (W7 check-in-mobile decision 4, superseding plan-week decision 7 for Today): "This week" shows my progress, my
// sessions' states, a running session and my partner's sessions waiting for my verdict, each with a secondary key.
// A session of mine still live in the week before (started late on Sunday, still running after midnight) ends here,
// inline and with a secondary key, because Plan week shows only this week and the next (round-2 review, RT1).
// Since wp5-rescue-mobile it also lists my partner's misses open to my rescue (RescueOffers, a secondary key to
// `/rescue/<id>`), and my own open rescue rows with their check-in (secondary keys), from this week and the week
// before, since a rescue of a Sunday miss lives in the missed week. My partner's submitted rescue row waits for my
// verdict in the pending list (`pendingForMe` reads `week.rescues`).
// With the profile unread (the
// session is signed in but `me` is null) and a partner in a pending pact, nobody can tell whose signature is
// owed, so Today says so with Retry and offers no primary key (never Share invite to a pair). States per UX-SPEC 5: a
// skeleton of both people and the band while loading; an error with nothing cached says so with Retry; an
// error over a cached pact keeps it, with "Couldn't refresh. Retry." and the last-updated time. Since wp8-a11y-pass-2
// a Retry the user pressed that brings the data back says "Updated" on iOS (a11y.refreshed; never on mount and never
// on a background refetch, so the camera route test's one announcement on `/` holds).
import { useRouter } from 'expo-router';
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { Cast } from '../../components/Cast';
import { ScreenHeader } from '../../components/ScreenHeader';
import type { Pact } from '../../lib/api/pact';
import { planningErrorKind } from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { ChatLink } from '../chat/ChatLink';
import { CheckInPanel } from '../checkin/CheckInPanel';
import { myLiveSession, pendingForMe, previousWeekStart, verdictOf } from '../checkin/verdict';
import { VerdictLine } from '../checkin/VerdictLine';
import { WeekProgress } from '../checkin/WeekProgress';
import { LiveLink } from '../live/LiveLink';
import { sides, useCurrentPact } from '../pact/queries';
import { Skeleton } from '../pact/Skeleton';
import { useCurrentWeek, useWeek } from '../plan/queries';
import { useNow } from '../plan/useNow';
import { slotText } from '../plan/week';
import { isOpenRescue, myRescueRows, openOffersForMe } from '../rescue/rescue';
import { RescueOffers } from '../rescue/RescueOffers';
import { RescueRowItem } from '../rescue/RescueRowItem';
import { RecapLink } from '../recap/RecapLink';
import { TodayStreak } from '../streak/TodayStreak';
import { PendingVerify } from '../verify/PendingVerify';

function NoPact(): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  return (
    <View style={styles.fill} testID="today-none">
      <ScreenHeader title={t('today.none.title')} underChrome />
      <View style={styles.content}>
        <Text style={ui.body}>{t('today.none.lead')}</Text>
        <ActionButton label={t('today.none.invite')} onPress={() => router.push('/invite')} />
      </View>
    </View>
  );
}

/**
 * This week on Today, for an active pact once my profile is read (wp5-manual-checkin-mobile): my progress against
 * the target, the state of each of my sessions past planned, a running session with a key to Plan week (Start and
 * End live there), and my partner's sessions waiting for my verdict, from this week and the week before (a session
 * ended late on Sunday waits in a week that has rolled over; W7 check-in-mobile decision 4). A session of mine still
 * live in the week before gets its End here, since Plan week no longer shows that week. The block has its own
 * states: a skeleton while the week loads, and an error with Retry that leaves the rest of Today as it is.
 */
function ThisWeek({ pact, myId, partnerName }: { pact: Pact; myId: string; partnerName: string }): ReactElement {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  const now = useNow();
  const current = useCurrentWeek(pact.id);
  const prevStart = current.data ? previousWeekStart(current.data.week_start) : undefined;
  const previous = useWeek(pact.id, prevStart, current.data !== undefined);
  const tz = pact.timezone;
  const at = (iso: string) => slotText(iso, tz, i18n.language);
  // A Retry the user pressed keeps the error it answered (`errorUpdatedAt`): the read coming back from that error is
  // spoken once on iOS; a later error and its background recovery are another error, so they say nothing (wp8-a11y-pass-2).
  const [retriedWeek, setRetriedWeek] = useState<number | null>(null);
  const [retriedPrevious, setRetriedPrevious] = useState<number | null>(null);
  const weekBack = retriedWeek === current.errorUpdatedAt && current.data !== undefined && !current.isError;
  const previousBack = retriedPrevious === previous.errorUpdatedAt && previous.data !== undefined && !previous.isError;
  useAnnounce(weekBack ? t('a11y.refreshed') : null);
  useAnnounce(previousBack ? t('a11y.refreshed') : null);

  if (current.isPending) {
    return (
      <View testID="today-week-loading">
        <Skeleton label={t('loading')} variant="card" />
      </View>
    );
  }
  if (current.data === undefined) {
    const offline = planningErrorKind(current.error) === 'network';
    return (
      <View style={ui.block} testID="today-week-error">
        <ErrorText>{t(offline ? 'checkin.weekOffline' : 'checkin.weekError')}</ErrorText>
        <ActionButton
          label={t('retry')}
          onPress={() => {
            setRetriedWeek(current.errorUpdatedAt);
            void current.refetch();
          }}
          secondary
        />
      </View>
    );
  }

  const mine = current.data.plans.find((p) => p.user_id === myId);
  const shown = (mine?.sessions ?? []).filter((s) => verdictOf(s) !== 'planned');
  const running = shown.find((s) => s.status === 'live');
  const runningBefore = myLiveSession(previous.data, myId);
  const prevFailed = previous.isError && planningErrorKind(previous.error) !== 'not-found';
  const weeks = [current.data, previous.data];
  const myRescues = myRescueRows(weeks, myId).filter((r) => isOpenRescue(r.session));

  return (
    <View style={ui.block} testID="today-week">
      <Text style={ui.body} accessibilityRole="header">
        {t('checkin.weekTitle')}
      </Text>
      <RecapLink week={previous.data} />
      {mine !== undefined && <WeekProgress plan={mine} rescues={current.data.rescues} />}
      {shown.map((s) => (
        <VerdictLine key={s.id} session={s} prefix={at(s.slot_start_at)} />
      ))}
      {running !== undefined && (
        <View style={ui.block} testID="today-running">
          {running.started_at != null && (
            <Text style={ui.label}>{t('checkin.runningToday', { label: running.label, time: at(running.started_at) })}</Text>
          )}
          <ActionButton label={t('checkin.openPlan')} onPress={() => router.push('/plan')} secondary testID="today-open-plan" />
        </View>
      )}
      {runningBefore !== undefined && previous.data !== undefined && (
        <View style={ui.block} testID="today-running-before">
          <VerdictLine session={runningBefore} prefix={at(runningBefore.slot_start_at)} />
          <CheckInPanel
            session={runningBefore}
            pactId={pact.id}
            tz={tz}
            weekStatus={previous.data.status}
            myId={myId}
            now={now}
            secondary
          />
        </View>
      )}
      {myRescues.map((r) => (
        <View key={r.session.id} style={ui.block} testID={`today-rescue-row-${r.session.id}`}>
          <RescueRowItem
            session={r.session}
            weekStatus={r.week.status}
            tz={tz}
            myId={myId}
            partnerName={partnerName}
            now={now}
            secondary
          />
        </View>
      ))}
      <RescueOffers sessions={openOffersForMe(weeks, myId)} partnerName={partnerName} tz={tz} />
      <PendingVerify sessions={pendingForMe(weeks, myId, now)} partnerName={partnerName} tz={tz} />
      {prevFailed && (
        <View style={ui.block} testID="today-previous-error">
          <ErrorText>{t('checkin.weekError')}</ErrorText>
          <ActionButton
            label={t('retry')}
            onPress={() => {
              setRetriedPrevious(previous.errorUpdatedAt);
              void previous.refetch();
            }}
            secondary
          />
        </View>
      )}
    </View>
  );
}

export default function TodayScreen(): ReactElement {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  const me = useSession((s) => s.me);
  const loadMe = useSession((s) => s.loadMe);
  const current = useCurrentPact();
  // As in ThisWeek: the pact read a Retry brought back from the error it answered is spoken once on iOS.
  const [retried, setRetried] = useState<number | null>(null);
  useAnnounce(retried === current.errorUpdatedAt && current.data !== undefined && !current.isError ? t('a11y.refreshed') : null);
  const retry = () => {
    setRetried(current.errorUpdatedAt);
    void current.refetch();
  };

  if (current.isPending) {
    return (
      <View style={styles.fill}>
        <ScreenHeader title={t('today.title')} underChrome />
        <View style={styles.content}>
          <Skeleton label={t('loading')} variant="people" />
        </View>
      </View>
    );
  }
  if (current.isError && current.data === undefined) {
    return (
      <View style={styles.fill}>
        <ScreenHeader title={t('today.title')} underChrome />
        <View style={styles.content}>
          <ErrorText>{t('today.loadError')}</ErrorText>
          <ActionButton label={t('retry')} onPress={retry} secondary />
        </View>
      </View>
    );
  }
  const pact = current.pact;
  if (pact === null) return <NoPact />;

  const { known, mine, partner, alone } = sides(pact, me?.id);
  const owesSignature = pact.status === 'pending' && !alone && mine !== undefined && mine.signed_at === null;
  const owesInvite = pact.status === 'pending' && alone;
  const unknownSide = pact.status === 'pending' && !alone && !known;
  const time = new Date(current.dataUpdatedAt).toLocaleTimeString(i18n.language, { hour: '2-digit', minute: '2-digit' });

  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('today.title')} underChrome />
      <ScrollView contentContainerStyle={styles.content}>
        <Cast
          you={{ name: me?.display_name ?? t('cast.you') }}
          partner={{ name: partner?.display_name ?? t('today.partner') }}
        />
        {alone && <Text style={ui.body}>{t('pactTerms.waitingJoin')}</Text>}
        {pact.status === 'active' && <TodayStreak pact={pact} />}
        <ChatLink pact={pact} me={me} />
        <LiveLink pact={pact} me={me} />
        {pact.status === 'paused' && <Text style={ui.body}>{t('today.paused')}</Text>}
        {pact.status === 'completed' && <Text style={ui.body}>{t('today.completed')}</Text>}
        {unknownSide && (
          <View style={ui.block} testID="today-me-unknown">
            <ErrorText>{t('pactTerms.meUnknown')}</ErrorText>
            <ActionButton label={t('retry')} onPress={() => void loadMe()} secondary />
          </View>
        )}
        {current.isError && (
          <View style={ui.block} testID="today-stale">
            <ErrorText>{t('today.refreshError')}</ErrorText>
            <Text style={ui.label}>{t('today.lastUpdated', { time })}</Text>
            <ActionButton label={t('retry')} onPress={retry} secondary />
          </View>
        )}
        {owesSignature && <ActionButton label={t('today.sign')} onPress={() => router.push('/pact/terms')} />}
        {owesInvite && <ActionButton label={t('today.share')} onPress={() => router.push('/invite')} />}
        {pact.status === 'active' && <ActionButton label={t('today.plan')} onPress={() => router.push('/plan')} />}
        {pact.status === 'active' && me !== null && (
          <ThisWeek pact={pact} myId={me.id} partnerName={partner?.display_name ?? t('today.partner')} />
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
});
