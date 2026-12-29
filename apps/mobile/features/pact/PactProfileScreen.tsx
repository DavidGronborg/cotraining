// Screen 21, the pact profile (`/pact`). Read-only: the pact as the pacts list returns it (`useCurrentPact`, the
// one pact source, docs/DECISIONS.md W5 decision 9): both people (Cast), each member's weekly target, the
// status, the length, the dates and the forfeit. An active pact shows the server's streak through the band, read
// with the Streak screen's `useStreakView` (the stats API, W9 decisions, slice wp6-pact-profile-streak); before the
// first streak week it says so, and while the stats load or fail it shows no band. The app never computes a streak. The route exists only with a pact (`hasPact` in app/_layout.tsx, AC-8.5). States per UX-SPEC 5:
// a skeleton while loading; offline or an error with nothing cached says so with Retry; an error over a cached
// pact keeps it with "Couldn't refresh. Retry." and the last-updated time; a missing value shows its words.
// No pact actions (leave, pause, renew: a later slice), and no Modal. Since wp5-manual-checkin-mobile an active pact
// also shows this week: each member's progress against the target and each session's state, with its own states.
// Since W10 (wp9-report-block-admin, screen 23) the partner's row offers Report and Block only, inline: never for
// me, never without a partner, and Block only while the pact can still end (pending, active, paused).
import type { TFunction } from 'i18next';
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { Cast } from '../../components/Cast';
import { PactBand } from '../../components/PactBand';
import { ScreenHeader } from '../../components/ScreenHeader';
import { type Pact, type PactMember, pactErrorKind } from '../../lib/api/pact';
import { planningErrorKind } from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { verdictOf } from '../checkin/verdict';
import { BlockPanel } from '../report/BlockPanel';
import { ReportPanel } from '../report/ReportPanel';
import { VerdictLine } from '../checkin/VerdictLine';
import { WeekProgress } from '../checkin/WeekProgress';
import { useCurrentWeek } from '../plan/queries';
import { slotText } from '../plan/week';
import { useStreakView } from '../streak/useStreakView';
import { sides, useCurrentPact } from './queries';
import { Skeleton } from './Skeleton';

/** The statuses the API stores (the `ck_pacts_status` constraint); any other string reads "Status not known". */
const STATUSES = ['pending', 'active', 'paused', 'completed', 'ended'] as const;
type KnownStatus = (typeof STATUSES)[number];

/** The statuses a block can end (the pact machine's Leave: pending, active, paused). */
const BLOCKABLE: readonly string[] = ['pending', 'active', 'paused'];

/** The catalogue key for a status. The pacts list drops an ended or unknown pact (no pact, AC-8.5), so the
 * fallback guards a contract that types `status` as a plain string: never a raw key on screen. */
export function statusKey(status: string): `pactProfile.status.${KnownStatus | 'unknown'}` {
  return (STATUSES as readonly string[]).includes(status)
    ? `pactProfile.status.${status as KnownStatus}`
    : 'pactProfile.status.unknown';
}

function Shell({ title, children }: { title: string; children: ReactElement | ReactElement[] }): ReactElement {
  return (
    <View style={styles.fill}>
      <ScreenHeader title={title} underChrome />
      <View style={styles.content}>{children}</View>
    </View>
  );
}

function MemberRow({ member, name }: { member: PactMember | undefined; name: string }): ReactElement {
  const { t } = useTranslation();
  const target = member?.weekly_target;
  return (
    <View style={ui.block}>
      <Text style={ui.body}>{name}</Text>
      <Text style={ui.label}>
        {typeof target === 'number' ? t('pactProfile.weeklyTarget', { count: target }) : t('pactProfile.targetNotSet')}
      </Text>
    </View>
  );
}

function Fact({ label, children }: { label: string; children: string }): ReactElement {
  return (
    <View style={ui.block}>
      <Text style={ui.label}>{label}</Text>
      <Text style={ui.body}>{children}</Text>
    </View>
  );
}

/** A calendar day as `YYYY-MM-DD` parts. */
export type Day = { y: number; m: number; d: number };

function parseDay(value: string): Day | null {
  const match = /^(\d{4})-(\d{2})-(\d{2})/.exec(value);
  return match ? { y: Number(match[1]), m: Number(match[2]), d: Number(match[3]) } : null;
}

/** The calendar day an instant falls on in the pact's zone; null when the instant or the zone is unreadable. */
function dayIn(instant: number, zone: string): Day | null {
  if (Number.isNaN(instant)) return null;
  try {
    const parts = new Intl.DateTimeFormat('en-US', { timeZone: zone, year: 'numeric', month: 'numeric', day: 'numeric' })
      .formatToParts(new Date(instant));
    const get = (type: string) => Number(parts.find((p) => p.type === type)?.value);
    const day = { y: get('year'), m: get('month'), d: get('day') };
    return Number.isNaN(day.y + day.m + day.d) ? null : day;
  } catch {
    return null;
  }
}

/** The pact's first and last day (W6 decision 11). `starts_on` is a date with no zone, so it is read as a calendar
 * day, never as UTC midnight shown in the device zone. `ends_at` is the exclusive end, local midnight in the pact's
 * zone after its last week, so the last day is the start plus `length_weeks` weeks less a day; without a start it
 * is the day before `ends_at` in the pact's zone. */
export function pactDays(pact: Pick<Pact, 'starts_on' | 'ends_at' | 'length_weeks' | 'timezone'>): {
  first: Day | null;
  last: Day | null;
} {
  const first = pact.starts_on ? parseDay(pact.starts_on) : null;
  if (first && pact.ends_at) {
    const last = new Date(Date.UTC(first.y, first.m - 1, first.d + pact.length_weeks * 7 - 1));
    return { first, last: { y: last.getUTCFullYear(), m: last.getUTCMonth() + 1, d: last.getUTCDate() } };
  }
  return { first, last: pact.ends_at ? dayIn(Date.parse(pact.ends_at) - 1, pact.timezone) : null };
}

/** A calendar day in the reader's language, the same day on every device whatever its zone. */
export function formatDay(day: Day, language: string): string {
  return new Date(Date.UTC(day.y, day.m - 1, day.d)).toLocaleDateString(language, { timeZone: 'UTC' });
}

function dates(pact: Pact, language: string, t: TFunction): string {
  const { first, last } = pactDays(pact);
  const parts = [
    first ? t('pactProfile.starts', { date: formatDay(first, language) }) : null,
    last ? t('pactProfile.ends', { date: formatDay(last, language) }) : null,
  ].filter((p): p is string => p !== null);
  return parts.length > 0 ? parts.join(' · ') : t('pactProfile.datesNotSet');
}

/**
 * This week on the pact profile (wp5-manual-checkin-mobile): each member's progress against the target and the state
 * of each session past planned. Read-only, with its own states: a skeleton while the week loads, and an error line
 * with Retry that leaves the rest of the profile as it is.
 */
function ThisWeek({ pact, myId, myName, partnerName }: { pact: Pact; myId: string; myName: string; partnerName: string }): ReactElement {
  const { t, i18n } = useTranslation();
  const current = useCurrentWeek(pact.id);
  if (current.isPending) {
    return (
      <View testID="pact-profile-week-loading">
        <Skeleton label={t('loading')} variant="card" />
      </View>
    );
  }
  if (current.data === undefined) {
    const offline = planningErrorKind(current.error) === 'network';
    return (
      <View style={ui.block} testID="pact-profile-week-error">
        <ErrorText>{t(offline ? 'checkin.weekOffline' : 'checkin.weekError')}</ErrorText>
        <ActionButton label={t('retry')} onPress={() => void current.refetch()} secondary />
      </View>
    );
  }
  const plans = [...current.data.plans].sort((a, b) => Number(b.user_id === myId) - Number(a.user_id === myId));
  return (
    <View style={ui.block} testID="pact-profile-week">
      <Text style={ui.label} accessibilityRole="header">
        {t('checkin.weekTitle')}
      </Text>
      {plans.map((plan) => (
        <View key={plan.user_id} style={ui.block}>
          <WeekProgress plan={plan} name={plan.user_id === myId ? myName : partnerName} rescues={current.data.rescues} />
          {plan.sessions
            .filter((s) => verdictOf(s) !== 'planned')
            .map((s) => (
              <VerdictLine key={s.id} session={s} prefix={slotText(s.slot_start_at, pact.timezone, i18n.language)} />
            ))}
        </View>
      ))}
    </View>
  );
}

/** The server's streak for an active pact: the band, the empty line before the first streak week, else nothing. */
function ProfileStreak({ pact }: { pact: Pact }): ReactElement | null {
  const { t } = useTranslation();
  const { view } = useStreakView(pact);
  if (view === undefined) return null;
  if (view.kind === 'empty') {
    return (
      <Text style={ui.body} testID="pact-streak-empty">
        {t('streak.empty')}
      </Text>
    );
  }
  return <PactBand {...view.props} />;
}

export default function PactProfileScreen(): ReactElement {
  const { t, i18n } = useTranslation();
  const me = useSession((s) => s.me);
  const current = useCurrentPact();
  const title = t('pactProfile.title');

  if (current.isPending) {
    return (
      <Shell title={title}>
        <Skeleton label={t('loading')} variant="people" />
      </Shell>
    );
  }
  if (current.isError && current.data === undefined) {
    const offline = pactErrorKind(current.error) === 'network';
    return (
      <Shell title={title}>
        <View style={ui.block} testID={offline ? 'pact-profile-offline' : 'pact-profile-error'}>
          <ErrorText>{t(offline ? 'pactProfile.offline' : 'pactProfile.loadError')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void current.refetch()} secondary />
        </View>
      </Shell>
    );
  }
  const pact = current.pact;
  if (pact === null) {
    return (
      <Shell title={title}>
        <Text style={ui.body} testID="pact-profile-none">
          {t('pactProfile.none')}
        </Text>
      </Shell>
    );
  }

  const { mine, partner, alone } = sides(pact, me?.id);
  const myName = me?.display_name ?? t('cast.you');
  const partnerName = partner?.display_name ?? t('today.partner');
  const time = new Date(current.dataUpdatedAt).toLocaleTimeString(i18n.language, { hour: '2-digit', minute: '2-digit' });
  const status = t(statusKey(pact.status));
  const forfeit = pact.forfeit_text?.trim();

  return (
    <View style={styles.fill}>
      <ScreenHeader title={title} underChrome />
      <ScrollView contentContainerStyle={styles.content} testID="pact-profile">
        <Cast you={{ name: myName }} partner={{ name: partnerName }} />
        {pact.status === 'active' && <ProfileStreak pact={pact} />}
        <View style={ui.block}>
          <Text style={ui.label} accessibilityRole="header">
            {t('pactProfile.members')}
          </Text>

          <MemberRow member={mine} name={myName} />
          {alone ? (
            <Text style={ui.body}>{t('pactTerms.waitingJoin')}</Text>
          ) : (
            <MemberRow member={partner} name={partnerName} />
          )}
          {partner !== undefined && (
            <View style={ui.block} testID="pact-profile-safety">
              <ReportPanel targetKind="profile" targetId={partner.user_id} name={partnerName} />
              {BLOCKABLE.includes(pact.status) && <BlockPanel pactId={pact.id} name={partnerName} />}
            </View>
          )}
        </View>
        {pact.status === 'active' && me !== null && (
          <ThisWeek pact={pact} myId={me.id} myName={myName} partnerName={partnerName} />
        )}
        <Fact label={t('pactProfile.statusLabel')}>{status}</Fact>
        <Fact label={t('pactProfile.lengthLabel')}>{t('pactProfile.length', { count: pact.length_weeks })}</Fact>
        <Fact label={t('pactProfile.datesLabel')}>{dates(pact, i18n.language, t)}</Fact>
        <Fact label={t('pactProfile.forfeit')}>{forfeit ? forfeit : t('pactProfile.forfeitNotSet')}</Fact>
        {current.isError && (
          <View style={ui.block} testID="pact-profile-stale">
            <ErrorText>{t('today.refreshError')}</ErrorText>
            <Text style={ui.label}>{t('today.lastUpdated', { time })}</Text>
            <ActionButton label={t('retry')} onPress={() => void current.refetch()} secondary />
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
