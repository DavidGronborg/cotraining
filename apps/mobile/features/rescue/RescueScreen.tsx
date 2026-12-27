// Screen 19, Missed session and rescue (`/rescue/[session]`, SPEC AC-5.5, AC-5.6), on the manual path (cotraining-D8).
// The route names the missed session and exists only with a pact (`hasPact` in app/_layout.tsx, AC-8.5); it is reached
// from Today's rescue offer and from the missed row on Plan week.
//
// The API has no offer record: the offer is a missed session of my partner with no rescue row and the week's
// allowance left, and the claim is its acceptance (docs/DECISIONS.md W8 decisions, slice wp5-rescue-mobile). So the
// screen reads the missed session and its week (`week.rescues`) and derives its state with features/rescue/rescue.ts:
// offered (my partner's miss: Take the rescue, the one primary key), offered and read-only (my own miss: my partner
// can rescue it; the API refuses the owner, `owner_cannot_rescue`), offer sending (the claim in flight), error with
// Retry ("Couldn't send the offer."), the conflict "No rescues left this week." (from the week, or from the server's
// `no_rescue_available` when the week was stale), the other refusals in their own words, and accepted (a rescue row
// exists). Once accepted, the rescuer starts, runs and ends the rescue as a session of its own with the landed panel
// (CheckInPanel), and the missed member opens it at `/verify/<rescue id>` once it waits for a verdict.
//
// States per UX-SPEC 5: a skeleton while loading; offline or an error with nothing cached says so with Retry; a session
// that is not there (or not mine to see, one 404) says so with a key to Today; a failed refresh over cached data keeps
// it with "Couldn't refresh" and the time; my profile unread says so with Retry and offers nothing. A session that is
// not open to rescue says so with its state, from the session alone. No sheet and no Modal: the camera-live pill stays
// visible (it is mounted by the root layout only). Confirmations are inline text in a polite live region.
import { useLocalSearchParams, useRouter } from 'expo-router';
import type { ReactElement } from 'react';
import type { TFunction } from 'i18next';
import { useTranslation } from 'react-i18next';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { ScreenHeader } from '../../components/ScreenHeader';
import { checkinErrorKind } from '../../lib/api/checkin';
import { type PlannedSession, planningErrorKind, type Week } from '../../lib/api/planning';
import { rescueErrorKind } from '../../lib/api/rescue';
import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { useSessionById } from '../checkin/queries';
import { VerdictLine } from '../checkin/VerdictLine';
import { sides, useCurrentPact } from '../pact/queries';
import { Skeleton } from '../pact/Skeleton';
import { useWeek } from '../plan/queries';
import { useNow } from '../plan/useNow';
import { slotText } from '../plan/week';
import { useRescueSession } from './queries';
import { claimFailure } from './refusal';
import { isRescueCandidate, isRescueUnderWay, rescueOf, rescueOfferFor } from './rescue';
import { RescueRowItem } from './RescueRowItem';
import { RESCUE_WINDOW_HOURS } from './rules';

function Shell({ children }: { children: ReactElement | ReactElement[] }): ReactElement {
  const { t } = useTranslation();
  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('rescue.title')} underChrome />
      <View style={styles.content}>{children}</View>
    </View>
  );
}

type Who = { myId: string; partnerName: string; tz: string; now: number };

/** The accepted state's lead line: who rescues. */
function acceptedLead(row: PlannedSession, who: Who, t: TFunction): string {
  return row.user_id === who.myId ? t('rescue.acceptedMine') : t('rescue.accepted', { name: who.partnerName });
}

/**
 * The accepted state: who rescues, and the rescue row with the rescuer's check-in or the missed member's Verify. The
 * lead line says the rescue is under way only until the row is submitted (`isRescueUnderWay`); from then on the row's
 * own VerdictLine says where it stands (waiting, verified, disputed or missed) (rework round 2, F-m1).
 */
function Accepted({ row, week, who }: { row: PlannedSession; week: Week; who: Who }): ReactElement {
  const { t } = useTranslation();
  const lead = acceptedLead(row, who, t);
  return (
    <View style={ui.block} testID="rescue-accepted">
      {isRescueUnderWay(row) && (
        <Text style={ui.body} accessibilityLiveRegion="polite" testID="rescue-under-way">
          {lead}
        </Text>
      )}
      <RescueRowItem
        session={row}
        weekStatus={week.status}
        tz={who.tz}
        myId={who.myId}
        partnerName={who.partnerName}
        now={who.now}
      />
    </View>
  );
}

/** The offer, the claim and what follows, once the missed session and its week are read. */
function Offer({ session, week, who }: { session: PlannedSession; week: Week; who: Who }): ReactElement {
  const { t } = useTranslation();
  const claim = useRescueSession(session.pact_id);
  const claimed = claim.data?.rescue_of === session.id ? claim.data : undefined;
  const row = rescueOf(week, session.id) ?? claimed;
  const failure = claim.error == null ? null : claimFailure(rescueErrorKind(claim.error));
  // iOS has no live region: "Sending" is spoken while the claim is on its way, and the accepted line when the claim
  // lands on the open screen; neither on mount (slice wp8-a11y-pass-1).
  useAnnounce(
    claim.isPending ? t('rescue.sending') : row !== undefined && isRescueUnderWay(row) ? acceptedLead(row, who, t) : null,
  );

  if (row !== undefined) return <Accepted row={row} week={week} who={who} />;

  const offer = rescueOfferFor(session, week, who.myId);
  if (offer === 'no-rescues-left' || failure?.state === 'none-left') {
    return (
      <View style={ui.block} testID="rescue-no-left">
        <ErrorText>{t('rescue.noneLeft')}</ErrorText>
      </View>
    );
  }
  if (offer === 'own') {
    return (
      <View style={ui.block} testID="rescue-own">
        <Text style={ui.body}>{t('rescue.own', { name: who.partnerName })}</Text>
        <Text style={ui.label}>{t('rescue.window', { hours: RESCUE_WINDOW_HOURS })}</Text>
      </View>
    );
  }
  if (offer !== 'offered') {
    return (
      <View style={ui.block} testID="rescue-not-open">
        <Text style={ui.body}>{t('rescue.notOpen')}</Text>
      </View>
    );
  }
  if (failure?.state === 'refused') {
    return (
      <View style={ui.block} testID="rescue-refused">
        <ErrorText>{t(failure.key)}</ErrorText>
      </View>
    );
  }

  const send = () => claim.mutate({ sessionId: session.id });
  return (
    <View style={ui.block}>
      <Text style={ui.label}>{t('rescue.window', { hours: RESCUE_WINDOW_HOURS })}</Text>
      {failure?.state === 'retry' ? (
        <View style={ui.block} testID="rescue-error">
          <ErrorText>{t('rescue.error')}</ErrorText>
          {failure.offline && <Text style={ui.label}>{t('rescue.sendOffline')}</Text>}
          <ActionButton label={t('retry')} onPress={send} busy={claim.isPending} testID="rescue-retry" />
        </View>
      ) : (
        <ActionButton label={t('rescue.take')} onPress={send} busy={claim.isPending} testID="rescue-take" />
      )}
      {claim.isPending && (
        <Text style={ui.label} accessibilityLiveRegion="polite" testID="rescue-sending">
          {t('rescue.sending')}
        </Text>
      )}
    </View>
  );
}

/** The missed session's week, with its own loading, offline, error and stale states. */
function WeekPart({ session, who }: { session: PlannedSession; who: Who }): ReactElement {
  const { t, i18n } = useTranslation();
  const week = useWeek(session.pact_id, session.week_start);
  if (week.isPending) {
    return (
      <View testID="rescue-week-loading">
        <Skeleton label={t('loading')} variant="card" />
      </View>
    );
  }
  if (week.data === undefined) {
    const offline = planningErrorKind(week.error) === 'network';
    return (
      <View style={ui.block} testID={offline ? 'rescue-week-offline' : 'rescue-week-error'}>
        <ErrorText>{t(offline ? 'checkin.weekOffline' : 'checkin.weekError')}</ErrorText>
        <ActionButton label={t('retry')} onPress={() => void week.refetch()} secondary />
      </View>
    );
  }
  const time = new Date(week.dataUpdatedAt).toLocaleTimeString(i18n.language, { hour: '2-digit', minute: '2-digit' });
  return (
    <>
      <Offer session={session} week={week.data} who={who} />
      {week.isError && (
        <View style={ui.block} testID="rescue-week-stale">
          <ErrorText>{t('today.refreshError')}</ErrorText>
          <Text style={ui.label}>{t('today.lastUpdated', { time })}</Text>
          <ActionButton label={t('retry')} onPress={() => void week.refetch()} secondary />
        </View>
      )}
    </>
  );
}

export default function RescueScreen(): ReactElement {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  const params = useLocalSearchParams<{ session?: string | string[] }>();
  const sessionId = Array.isArray(params.session) ? params.session[0] : params.session;
  const me = useSession((s) => s.me);
  const loadMe = useSession((s) => s.loadMe);
  const now = useNow();
  const pact = useCurrentPact().pact;
  const query = useSessionById(sessionId, me !== null);

  // Without my profile the screen cannot tell my miss from my partner's: it says so and offers nothing.
  if (me === null) {
    return (
      <Shell>
        <View style={ui.block} testID="rescue-me-unknown">
          <ErrorText>{t('pactTerms.meUnknown')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void loadMe()} secondary />
        </View>
      </Shell>
    );
  }
  if (query.isPending) {
    return (
      <Shell>
        <View testID="rescue-loading">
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
          <View style={ui.block} testID="rescue-not-found">
            <Text style={ui.body}>{t('rescue.notFound')}</Text>
            <ActionButton label={t('rescue.backToday')} onPress={() => router.replace('/')} secondary />
          </View>
        </Shell>
      );
    }
    const offline = kind === 'network';
    return (
      <Shell>
        <View style={ui.block} testID={offline ? 'rescue-offline' : 'rescue-error-load'}>
          <ErrorText>{t(offline ? 'rescue.offline' : 'rescue.loadError')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void query.refetch()} secondary />
        </View>
      </Shell>
    );
  }

  const session = query.data;
  const tz = pact?.timezone ?? me.timezone ?? 'UTC';
  const at = slotText(session.slot_start_at, tz, i18n.language);
  const own = session.user_id === me.id;
  const partnerName = (pact ? sides(pact, me.id).partner?.display_name : undefined) ?? t('today.partner');
  const who: Who = { myId: me.id, partnerName, tz, now };
  const time = new Date(query.dataUpdatedAt).toLocaleTimeString(i18n.language, { hour: '2-digit', minute: '2-digit' });

  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('rescue.title')} underChrome />
      <ScrollView contentContainerStyle={styles.content} testID="rescue">
        <Text style={ui.body}>{own ? t('rescue.missedMine', { time: at }) : t('rescue.missed', { name: partnerName, time: at })}</Text>
        <VerdictLine session={session} />
        {isRescueCandidate(session) ? (
          <WeekPart session={session} who={who} />
        ) : (
          <View style={ui.block} testID="rescue-not-open">
            <Text style={ui.body}>{t('rescue.notOpen')}</Text>
          </View>
        )}
        {query.isError && (
          <View style={ui.block} testID="rescue-stale">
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
});
