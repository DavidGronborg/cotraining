// Screen 20, the week recap (`/recap/[week]`, AC-6.5). The route exists only with a pact (`hasPact` in app/_layout.tsx,
// AC-8.5); a closed week's recap link on Today and Plan week opens it (RecapLink). It is reachable only for a closed
// week (UX-SPEC 5 row 20): the screen reads the week first and asks for the recap only once the week says `succeeded`
// or `failed` (features/recap/view.ts `isClosedWeek`); an open week says it is not over and the recap is never asked
// for. A parameter that is not a Monday date is not a week, and makes no call.
//
// It shows what the API returns: each member's sessions (verified against the target, missed, rescued), the streak
// change (the count the week reached, or that it ended, neutrally: "Nobody's fault"), the week's XP, and each forfeit
// owed in the pact's own words, plainly and never as an amount (E6-4). A loaded recap is shared as text through the
// share sheet (react-native `Share`): the date, each member's sessions, the streak change and the XP (`recapShare` in
// view.ts), never the forfeit text. Gap, not a placeholder: AC-6.5's best snap (the user's pick) has no source before
// the camera loop (D6), so the screen draws no snap block and no image; the best snap and a shareable image remain
// follow-ups, the image needing a view-to-image library and a new dev build (docs/DECISIONS.md W12b wp6-mobile-recap).
//
// States per UX-SPEC 5: a skeleton while loading; an error (or offline) says so with Retry; a week with no row says so
// with a key to Today. Inline states only, no sheet and no Modal: the camera-live pill stays visible.
//
// Accessibility (wp8-a11y-pass-2, AC-8.7): each member's figures read as one element (name, approved, missed, rescued),
// and so does the streak change (the chip's words, then its line), after their headers; a Retry that brings the recap
// back says "Updated" on iOS.
import { useLocalSearchParams, useRouter } from 'expo-router';
import { type ReactElement, type ReactNode, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, Share, StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { StreakChip, type StreakProps, useStreakWords } from '../../components/PactBand';
import { ScreenHeader } from '../../components/ScreenHeader';
import { planningErrorKind } from '../../lib/api/planning';
import { statsErrorKind } from '../../lib/api/stats';
import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { sides, useCurrentPact } from '../pact/queries';
import { Skeleton } from '../pact/Skeleton';
import { useWeek } from '../plan/queries';
import { useWeekRecap } from './queries';
import { isClosedWeek, type MemberLine, parseWeekParam, recapShare, recapView } from './view';

function Shell({ children }: { children: ReactNode }): ReactElement {
  const { t } = useTranslation();
  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('recap.title')} underChrome />
      <ScrollView contentContainerStyle={styles.content}>{children}</ScrollView>
    </View>
  );
}

function Loading(): ReactElement {
  const { t } = useTranslation();
  return (
    <Shell>
      <View testID="recap-loading">
        <Skeleton label={t('loading')} variant="card" />
      </View>
    </Shell>
  );
}

function NotFound(): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  return (
    <Shell>
      <View style={ui.block} testID="recap-not-found">
        <Text style={ui.body}>{t('recap.notFound')}</Text>
        <ActionButton label={t('verify.backToday')} onPress={() => router.replace('/')} secondary />
      </View>
    </Shell>
  );
}

function Failed({ offline, onRetry }: { offline: boolean; onRetry: () => void }): ReactElement {
  const { t } = useTranslation();
  return (
    <Shell>
      <View style={ui.block} testID={offline ? 'recap-offline' : 'recap-error'}>
        <ErrorText>{t(offline ? 'recap.offline' : 'recap.loadError')}</ErrorText>
        <ActionButton label={t('retry')} onPress={onRetry} secondary testID="recap-retry" />
      </View>
    </Shell>
  );
}

function Member({ line, name }: { line: MemberLine; name: string }): ReactElement {
  const { t } = useTranslation();
  const counted =
    line.target === null
      ? t('recap.counted', { count: line.counted })
      : t('recap.countedOf', { counted: line.counted, target: line.target });
  const missed = t('recap.missed', { count: line.missed });
  const rescued = line.rescued > 0 ? t('recap.rescued', { count: line.rescued }) : null;
  return (
    <View
      style={ui.block}
      testID={`recap-member-${line.isMe ? 'me' : 'partner'}`}
      accessible
      accessibilityRole="text"
      accessibilityLabel={[name, counted, missed, rescued].filter(Boolean).join(', ')}
    >
      <Text style={ui.body}>{name}</Text>
      <Text style={ui.label}>{counted}</Text>
      <Text style={ui.label}>{missed}</Text>
      {rescued !== null && <Text style={ui.label}>{rescued}</Text>}
    </View>
  );
}

/** The streak change as one element: the chip's words, then the line that says what the week did to the streak. */
function StreakChange({ chip, line }: { chip: StreakProps; line: string }): ReactElement {
  const words = useStreakWords(chip);
  return (
    <View
      style={ui.block}
      testID="recap-streak-change"
      accessible
      accessibilityRole="text"
      accessibilityLabel={[words.label, line].join(', ')}
    >
      <StreakChip {...chip} />
      <Text style={ui.label}>{line}</Text>
    </View>
  );
}

function dayText(weekStart: string, language: string): string {
  return new Date(`${weekStart}T12:00:00Z`).toLocaleDateString(language, { day: 'numeric', month: 'long', timeZone: 'UTC' });
}

export default function RecapScreen(): ReactElement {
  const { t, i18n } = useTranslation();
  const params = useLocalSearchParams<{ week?: string | string[] }>();
  const weekStart = parseWeekParam(params.week) ?? undefined;
  const me = useSession((s) => s.me);
  const { pact } = useCurrentPact();
  const week = useWeek(pact?.id, weekStart, weekStart !== undefined);
  const closed = isClosedWeek(week.data?.status);
  const recap = useWeekRecap(pact?.id, weekStart, closed);
  // The error a Retry answered (the week's or the recap's): the recap coming back from it is spoken once on iOS.
  const [retriedWeek, setRetriedWeek] = useState<number | null>(null);
  const [retriedRecap, setRetriedRecap] = useState<number | null>(null);
  const shown = recap.data !== undefined && !recap.isError;
  const back =
    shown &&
    ((retriedWeek === week.errorUpdatedAt && !week.isError) || retriedRecap === recap.errorUpdatedAt);
  useAnnounce(back ? t('a11y.refreshed') : null);

  if (weekStart === undefined) return <NotFound />;
  if (week.data === undefined) {
    if (week.isPending) return <Loading />;
    const kind = planningErrorKind(week.error);
    if (kind === 'not-found') return <NotFound />;
    return (
      <Failed
        offline={kind === 'network'}
        onRetry={() => {
          setRetriedWeek(week.errorUpdatedAt);
          void week.refetch();
        }}
      />
    );
  }
  if (!closed) {
    return (
      <Shell>
        <Text style={ui.body} testID="recap-not-closed">
          {t('recap.notClosed')}
        </Text>
      </Shell>
    );
  }
  if (recap.data === undefined) {
    if (recap.isPending) return <Loading />;
    const kind = statsErrorKind(recap.error);
    if (kind === 'not-found') return <NotFound />;
    return (
      <Failed
        offline={kind === 'network'}
        onRetry={() => {
          setRetriedRecap(recap.errorUpdatedAt);
          void recap.refetch();
        }}
      />
    );
  }

  const view = recapView(recap.data, me?.id);
  const partner = pact && me ? sides(pact, me.id).partner : undefined;
  const nameOf = (line: { isMe: boolean }) =>
    line.isMe ? (me?.display_name ?? t('cast.you')) : (partner?.display_name ?? t('today.partner'));
  const partnerName = partner?.display_name ?? t('today.partner');
  const date = dayText(recap.data.week_start, i18n.language);
  const counted = (line: Pick<MemberLine, 'counted' | 'target'>) =>
    line.target === null
      ? t('recap.counted', { count: line.counted })
      : t('recap.countedOf', { counted: line.counted, target: line.target });
  // The share text says what the screen shows, from `recapShare`: never the forfeit text, never a snap (D6, E6-5).
  const share = () => {
    const data = recapShare(view);
    const members = data.members
      .map((m) => t('recap.shareMember', { name: nameOf(m), sessions: counted(m) }))
      .join('\n');
    const streak = data.change.kind === 'reached' ? t('recap.reached', { count: data.change.weeks }) : t('recap.ended');
    const message = t('recap.shareMessage', { date, members, streak, xp: t('recap.xp', { xp: data.xp }) });
    void Share.share({ message }).catch(() => undefined);
  };

  return (
    <Shell>
      <View style={ui.block} testID="recap">
        <Text style={ui.body} accessibilityRole="header">
          {t('recap.week', { date: dayText(recap.data.week_start, i18n.language) })}
        </Text>
      </View>
      <View style={ui.block} testID="recap-sessions">
        <Text style={ui.body} accessibilityRole="header">
          {t('recap.sessions')}
        </Text>
        {view.members.map((line) => (
          <Member key={line.userId} line={line} name={nameOf(line)} />
        ))}
      </View>
      <View style={ui.block} testID="recap-streak">
        <Text style={ui.body} accessibilityRole="header">
          {t('streak.title')}
        </Text>
        {view.change.kind === 'reached' ? (
          <StreakChange
            chip={{ state: 'building', weeks: view.change.weeks }}
            line={t('recap.reached', { count: view.change.weeks })}
          />
        ) : (
          <StreakChange chip={{ state: 'lost', weeks: 0 }} line={t('recap.ended')} />
        )}
      </View>
      <Text style={ui.body} testID="recap-xp">
        {t('recap.xp', { xp: view.xp })}
      </Text>
      <View style={ui.block} testID="recap-forfeits">
        <Text style={ui.body} accessibilityRole="header">
          {t('recap.forfeits')}
        </Text>
        {view.forfeits.length === 0 ? (
          <Text style={ui.label}>{t('recap.noForfeit')}</Text>
        ) : (
          view.forfeits.map((f) => {
            const text = f.text ?? t('pactProfile.forfeitNotSet');
            return (
              <Text key={f.id} style={ui.label} testID="recap-forfeit">
                {f.debtorIsMe ? t('recap.forfeitYou', { text }) : t('recap.forfeitPartner', { name: partnerName, text })}
              </Text>
            );
          })
        )}
      </View>
      <ActionButton label={t('recap.share')} onPress={share} secondary testID="recap-share" />
    </Shell>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
});
