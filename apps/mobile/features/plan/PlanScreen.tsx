// Screen 6, Plan week (`/plan`, AC-3.1 to AC-3.4). The route exists only with a pact (`hasPact` in
// app/_layout.tsx, AC-8.5) and plans only an active one (docs/DECISIONS.md W6 decision 13). It shows the pact's
// current week and, once that has locked, the next week (the lock is the Sunday evening before a week, so "the
// coming week" is planned while the current one runs). Days and times are the pact's zone.
//
// A week still `planning`: my own plan as day and time chips, exactly my weekly target (never more: SlotPicker),
// saved as the whole week (a slot that stays put keeps its label and tags); my partner's plan only as "has
// planned" or "hasn't planned yet", never its days (W6 decision 5). Any other week (`locked`, or a settled
// `succeeded` or `failed`, all locked as the server reads them): both plans, read-only, each session with its
// reschedule state (SessionRow), and plain words for a partner placed short of the target (W6 decision 8). Since
// wp5-manual-checkin-mobile a locked week also shows each member's progress against the target (WeekProgress), each
// session's verdict, my check-in (Start, running, End) and Verify on my partner's submitted session (SessionRow).
// Since wp5-rescue-mobile a locked week also says each missed session's rescue state on its row (a Rescue key on my
// partner's open miss) and lists the week's rescue rows (`week.rescues`, never in `plan.sessions`) under Rescues:
// my own with its check-in, my partner's with Verify once it waits for my verdict (RescueRowItem).
//
// States per UX-SPEC 5: a skeleton while loading; my profile unread says so with Retry; offline (a network error)
// and an error with nothing cached each say so with Retry; a pact that is not active says when it can be planned;
// an empty plan says so with the target; a refusal shows its plain words. Confirmations are inline text in a
// polite live region, never a toast, sheet or Modal: the camera-live pill stays visible (it is mounted by the root
// layout, not here). The clock ticks (useNow), so an open screen withdraws a move once its slot starts. Since
// wp6-streak-recap-mobile a closed week before the current one links to its recap at the top (RecapLink). Since
// wp8-a11y-pass-2 a saved plan is spoken on iOS (Android reads the live region), and a locked week's sub-titles (yours,
// your partner's, rescues) are headers; the reading order is the render order.
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { ScreenHeader } from '../../components/ScreenHeader';
import type { Pact } from '../../lib/api/pact';
import { type MemberPlan, planningErrorKind, type Slot, type Week } from '../../lib/api/planning';
import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { previousWeekStart } from '../checkin/verdict';
import { WeekProgress } from '../checkin/WeekProgress';
import { sides, useCurrentPact } from '../pact/queries';
import { rescueOf, rescueOfferFor } from '../rescue/rescue';
import { RescueRowItem } from '../rescue/RescueRowItem';
import { RESCHEDULES_PER_USER_PER_WEEK } from '../pact/rules';
import { Skeleton } from '../pact/Skeleton';
import { RecapLink } from '../recap/RecapLink';
import { useCurrentWeek, usePutPlan, useWeek } from './queries';
import { refusalKey } from './refusal';
import { SessionRow } from './SessionRow';
import { type Choice, SlotPicker } from './SlotPicker';
import { useNow } from './useNow';
import { canAddSlot, canSavePlan, localDayOf, localMinuteOf, localToInstant, nextWeekStart, rescheduleUsed, slotText } from './week';

type Who = { pact: Pact; myId: string; partnerName: string; now: number };

function Shell({ children }: { children: ReactElement | ReactElement[] }): ReactElement {
  const { t } = useTranslation();
  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('plan.title')} underChrome />
      <View style={styles.content}>{children}</View>
    </View>
  );
}

function plansOf(week: Week, myId: string): { mine?: MemberPlan; theirs?: MemberPlan } {
  return {
    mine: week.plans.find((p) => p.user_id === myId),
    theirs: week.plans.find((p) => p.user_id !== myId),
  };
}

function choiceOf(plan: MemberPlan | undefined, tz: string): Choice {
  const out: Choice = {};
  for (const s of plan?.sessions ?? []) out[localDayOf(s.slot_start_at, tz)] = localMinuteOf(s.slot_start_at, tz);
  return out;
}

/**
 * The slots to save: each chosen day at its chosen time, as a pact-zone instant. A slot that stays where a saved
 * session already is keeps that session's label and tags (round-1 review, RT13); a new or moved one takes the
 * default label and no tags.
 */
function slotsOf(choice: Choice, mine: MemberPlan | undefined, tz: string, defaultLabel: string): Slot[] {
  return Object.keys(choice)
    .sort()
    .map((day) => {
      const startAt = localToInstant(day, choice[day], tz);
      const kept = mine?.sessions.find((s) => Date.parse(s.slot_start_at) === Date.parse(startAt));
      return kept ? { start_at: startAt, label: kept.label, tags: [...kept.tags] } : { start_at: startAt, label: defaultLabel, tags: [] };
    });
}

function PlanningWeek({ week, who }: { week: Week; who: Who }): ReactElement {
  const { t, i18n } = useTranslation();
  const { pact, myId, partnerName, now } = who;
  const tz = pact.timezone;
  const { mine, theirs } = plansOf(week, myId);
  const memberTarget = sides(pact, myId).mine?.weekly_target;
  const target = mine?.weekly_target ?? memberTarget ?? 0;
  const [choice, setChoice] = useState<Choice>(() => choiceOf(mine, tz));
  const [saved, setSaved] = useState(false);
  useAnnounce(saved ? t('plan.saved') : null);
  const put = usePutPlan(pact.id, week.week_start);
  const count = Object.keys(choice).length;

  function save() {
    const slots = slotsOf(choice, mine, tz, t('plan.defaultLabel'));
    setSaved(false);
    put.mutate(slots, { onSuccess: () => setSaved(true) });
  }

  return (
    <View style={ui.block} testID={`plan-planning-${week.week_start}`}>
      <Text style={ui.body}>{t('plan.target', { count: target })}</Text>
      {(mine?.sessions.length ?? 0) === 0 && (
        <Text style={ui.label} testID="plan-empty">
          {t('plan.empty')}
        </Text>
      )}
      <SlotPicker
        weekStart={week.week_start}
        tz={tz}
        target={target}
        now={now}
        choice={choice}
        onChange={(next) => {
          setSaved(false);
          setChoice(next);
        }}
      />
      <Text style={ui.label} testID="plan-chosen">
        {t('plan.chosen', { count, target })}
      </Text>
      {target > 0 && !canAddSlot(count, target) && (
        <Text style={ui.label} testID="plan-target-reached">
          {t('plan.targetReached')}
        </Text>
      )}
      <ActionButton
        label={t('plan.save')}
        onPress={save}
        disabled={!canSavePlan(count, target)}
        busy={put.isPending}
        testID="plan-save"
      />
      {saved && (
        <Text style={ui.label} accessibilityLiveRegion="polite" testID="plan-saved">
          {t('plan.saved')}
        </Text>
      )}
      {put.isError && <ErrorText>{t(refusalKey(planningErrorKind(put.error)))}</ErrorText>}
      <Text style={ui.label}>{t('plan.locksAt', { time: slotText(week.locks_at, tz, i18n.language) })}</Text>
      {theirs !== undefined && (
        <Text style={ui.body} testID="plan-partner-status">
          {t(theirs.planned ? 'plan.partnerPlanned' : 'plan.partnerNotYet', { name: partnerName })}
        </Text>
      )}
    </View>
  );
}

function LockedWeek({ week, who }: { week: Week; who: Who }): ReactElement {
  const { t } = useTranslation();
  const { pact, myId, partnerName, now } = who;
  const { mine, theirs } = plansOf(week, myId);
  const own = mine?.sessions ?? [];
  const used = rescheduleUsed(own);
  const row = (s: MemberPlan['sessions'][number]) => (
    <SessionRow
      key={s.id}
      session={s}
      own={own}
      weekStart={week.week_start}
      weekStatus={week.status}
      pactId={pact.id}
      tz={pact.timezone}
      myId={myId}
      partnerName={partnerName}
      now={now}
      used={used}
      rescue={rescueOfferFor(s, week, myId)}
      rescueRow={rescueOf(week, s.id)}
    />
  );
  const rescues = week.rescues ?? [];
  const theirTarget = theirs?.weekly_target;
  const theirPlaced = theirs ? (theirs.placed ?? theirs.sessions.length) : 0;

  return (
    <View style={ui.block} testID="plan-locked">
      <Text style={ui.label}>{t('plan.lockedNote')}</Text>
      <Text style={ui.body} accessibilityRole="header">
        {t('plan.yours')}
      </Text>
      {mine !== undefined && <WeekProgress plan={mine} rescues={rescues} />}
      {own.length === 0 ? <Text style={ui.label}>{t('plan.noSessions')}</Text> : own.map(row)}
      {used >= RESCHEDULES_PER_USER_PER_WEEK && (
        <Text style={ui.label} testID="plan-quota-used">
          {t('plan.rescheduleUsed', { count: RESCHEDULES_PER_USER_PER_WEEK })}
        </Text>
      )}
      {theirs !== undefined && (
        <View style={ui.block} testID="plan-partner">
          <Text style={ui.body} accessibilityRole="header">
            {t('plan.partners', { name: partnerName })}
          </Text>
          <WeekProgress plan={theirs} rescues={rescues} />
          {theirs.sessions.length === 0 ? <Text style={ui.label}>{t('plan.noSessions')}</Text> : theirs.sessions.map(row)}
          {typeof theirTarget === 'number' && theirPlaced < theirTarget && (
            <Text style={ui.label} testID="plan-partner-shortfall">
              {t('plan.partnerShortfall', { name: partnerName, placed: theirPlaced, target: theirTarget })}
            </Text>
          )}
        </View>
      )}
      {rescues.length > 0 && (
        <View style={ui.block} testID="plan-rescues">
          <Text style={ui.body} accessibilityRole="header">
            {t('rescue.rescuesTitle')}
          </Text>
          {rescues.map((r) => (
            <RescueRowItem
              key={r.id}
              session={r}
              weekStatus={week.status}
              tz={pact.timezone}
              myId={myId}
              partnerName={partnerName}
              now={now}
            />
          ))}
        </View>
      )}
    </View>
  );
}

function WeekSection({ title, week, who }: { title: string; week: Week; who: Who }): ReactElement {
  return (
    <View style={ui.block}>
      <Text style={styles.section} accessibilityRole="header">
        {title}
      </Text>
      {week.status === 'planning' ? <PlanningWeek key={week.week_start} week={week} who={who} /> : <LockedWeek week={week} who={who} />}
    </View>
  );
}

function NextWeek({ pactId, weekStart, who }: { pactId: string; weekStart: string; who: Who }): ReactElement {
  const { t } = useTranslation();
  const next = useWeek(pactId, weekStart);
  if (next.isPending) return <Skeleton label={t('loading')} variant="card" />;
  if (next.isError || next.data === undefined) {
    const kind = planningErrorKind(next.error);
    if (kind === 'not-found' || kind === 'week_outside_pact') {
      return (
        <Text style={ui.label} testID="plan-no-next-week">
          {t('plan.noNextWeek')}
        </Text>
      );
    }
    return (
      <View style={ui.block} testID="plan-next-error">
        <ErrorText>{t(kind === 'network' ? 'plan.offline' : 'plan.nextError')}</ErrorText>
        <ActionButton label={t('retry')} onPress={() => void next.refetch()} secondary />
      </View>
    );
  }
  return <WeekSection title={t('plan.nextWeek')} week={next.data} who={who} />;
}

export default function PlanScreen(): ReactElement {
  const { t } = useTranslation();
  const me = useSession((s) => s.me);
  const loadMe = useSession((s) => s.loadMe);
  const now = useNow();
  const current = useCurrentPact();
  const pact = current.pact;
  const active = pact?.status === 'active';
  const week = useCurrentWeek(pact?.id, active);
  // The week before, for its recap link once it has closed (wp6-streak-recap-mobile; the key Today reads too).
  const prevStart = week.data ? previousWeekStart(week.data.week_start) : undefined;
  const previous = useWeek(pact?.id, prevStart, active && week.data !== undefined);

  if (current.isPending) {
    return (
      <Shell>
        <View testID="plan-loading">
          <Skeleton label={t('loading')} variant="card" />
        </View>
      </Shell>
    );
  }
  if (pact === null || !active) {
    return (
      <Shell>
        <Text style={ui.body} testID="plan-inactive">
          {t('plan.inactive')}
        </Text>
      </Shell>
    );
  }
  // Without my profile the screen cannot tell my plan from my partner's: it says so, as Today does, rather than
  // show my own plan under my partner's name (round-1 review, RT1).
  if (me === null) {
    return (
      <Shell>
        <View style={ui.block} testID="plan-me-unknown">
          <ErrorText>{t('pactTerms.meUnknown')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void loadMe()} secondary />
        </View>
      </Shell>
    );
  }
  if (week.isPending) {
    return (
      <Shell>
        <View testID="plan-loading">
          <Skeleton label={t('loading')} variant="card" />
        </View>
      </Shell>
    );
  }
  if (week.data === undefined) {
    const offline = planningErrorKind(week.error) === 'network';
    return (
      <Shell>
        <View style={ui.block} testID={offline ? 'plan-offline' : 'plan-error'}>
          <ErrorText>{t(offline ? 'plan.offline' : 'plan.loadError')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void week.refetch()} secondary />
        </View>
      </Shell>
    );
  }

  const who: Who = {
    pact,
    myId: me.id,
    partnerName: sides(pact, me.id).partner?.display_name ?? t('today.partner'),
    now,
  };
  const shown = week.data;
  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('plan.title')} underChrome />
      <ScrollView contentContainerStyle={styles.content} testID="plan">
        <RecapLink week={previous.data} />
        <WeekSection title={t('plan.thisWeek')} week={shown} who={who} />
        {shown.status !== 'planning' && <NextWeek pactId={pact.id} weekStart={nextWeekStart(shown.week_start)} who={who} />}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
  section: { fontSize: theme.font.body, fontWeight: '700', color: theme.color.ink },
});
