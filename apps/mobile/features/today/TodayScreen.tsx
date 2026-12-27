// Screen 5, Today (`/`). With no pact the only content is the invite path (AC-8.5): one heading, one line and
// one key to `/invite`, nothing of a pact. With a pact: both people (Cast), the pact band once the pact is
// active (a placeholder in `building` until W6 serves `streak_state`, docs/DECISIONS.md W5 decision 3) and the
// one primary key that is owed (AC-8.3): Sign the terms, Share invite, or none; and the Plan your week key to `/plan`
// once the pact is active (W7 decision 7: no week call here). With the profile unread (the
// session is signed in but `me` is null) and a partner in a pending pact, nobody can tell whose signature is
// owed, so Today says so with Retry and offers no primary key (never Share invite to a pair). States per UX-SPEC 5: a
// skeleton of both people and the band while loading; an error with nothing cached says so with Retry; an
// error over a cached pact keeps it, with "Couldn't refresh. Retry." and the last-updated time.
import { useRouter } from 'expo-router';
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { Cast } from '../../components/Cast';
import { PactBand } from '../../components/PactBand';
import { ScreenHeader } from '../../components/ScreenHeader';
import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { sides, useCurrentPact } from '../pact/queries';
import { Skeleton } from '../pact/Skeleton';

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

export default function TodayScreen(): ReactElement {
  const { t, i18n } = useTranslation();
  const router = useRouter();
  const me = useSession((s) => s.me);
  const loadMe = useSession((s) => s.loadMe);
  const current = useCurrentPact();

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
          <ActionButton label={t('retry')} onPress={() => void current.refetch()} secondary />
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
        {pact.status === 'active' && <PactBand state="building" weeks={0} />}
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
            <ActionButton label={t('retry')} onPress={() => void current.refetch()} secondary />
          </View>
        )}
        {owesSignature && <ActionButton label={t('today.sign')} onPress={() => router.push('/pact/terms')} />}
        {owesInvite && <ActionButton label={t('today.share')} onPress={() => router.push('/invite')} />}
        {pact.status === 'active' && <ActionButton label={t('today.plan')} onPress={() => router.push('/plan')} />}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
});
