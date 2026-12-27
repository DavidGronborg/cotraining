// Screen 4, the pact terms and signing (`/pact/terms`, AC-2.3). The root layout guards the route by
// `hasPact`, so it exists only for a user with a pact (AC-8.5). It states the terms, the Snaps row, the 90-day
// line, the screenshot line and the partner receive-consent (UX-SPEC 5 row 4 and 6 T8), takes the member's own
// weekly target (1 to 6, no preselection: the spec names no default) and signs. Every number comes from
// rules.ts. States: loading is a skeleton; one member is "Waiting for your partner to join"; signed by me only
// is "Waiting for <partner> to sign"; both signed is the signed line with a key to Today; a refused signature
// is "Couldn't save your signature. Retry." once the pact, read again, still waits for this signature. With the
// profile unread and two members, the screen cannot tell whose signature is owed: it says so with Retry.
import { Redirect, useRouter } from 'expo-router';
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';
import { ScreenHeader } from '../../components/ScreenHeader';
import type { Pact } from '../../lib/api/pact';
import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { sides, useCurrentPact, useSignPact } from './queries';
import {
  MEDIA_RETENTION_DAYS,
  SNAPS_PER_SESSION_MAX,
  SNAPS_PER_SESSION_MIN,
  WEEKLY_TARGET_MAX,
  WEEKLY_TARGET_MIN,
  weeklyTargets,
} from './rules';
import { Skeleton } from './Skeleton';

function Terms({ pact, partnerName }: { pact: Pact; partnerName: string | null }): ReactElement {
  const { t } = useTranslation();
  const start = partnerName ?? t('pactTerms.partnerStart');
  const inner = partnerName ?? t('pactTerms.partner');
  return (
    <View style={ui.block} testID="pact-terms">
      <Text style={ui.body}>{t('pactTerms.length', { weeks: t('pact.weeks', { count: pact.length_weeks }) })}</Text>
      <Text style={ui.body}>
        {pact.forfeit_text !== null && pact.forfeit_text.length > 0
          ? t('pactTerms.forfeit', { text: pact.forfeit_text })
          : t('pactTerms.noForfeit')}
      </Text>
      <View style={styles.row}>
        <Text style={ui.label}>{t('pactTerms.snapsLabel')}</Text>
        <Text style={ui.body}>{t('pactTerms.snaps', { min: SNAPS_PER_SESSION_MIN, max: SNAPS_PER_SESSION_MAX })}</Text>
      </View>
      <Text style={ui.body}>{t('pactTerms.kept', { days: MEDIA_RETENTION_DAYS })}</Text>
      <Text style={ui.body}>{t('pactTerms.screenshot', { partner: start, partnerAgain: inner })}</Text>
      <Text style={ui.body}>{t('pactTerms.consent')}</Text>
    </View>
  );
}

function SignForm({ pactId }: { pactId: string }): ReactElement {
  const { t } = useTranslation();
  const sign = useSignPact(pactId);
  const [target, setTarget] = useState<number | null>(null);
  return (
    <View style={ui.block}>
      <Text style={ui.label}>{t('pactTerms.targetLabel', { min: WEEKLY_TARGET_MIN, max: WEEKLY_TARGET_MAX })}</Text>
      <View style={styles.targets}>
        {weeklyTargets().map((n) => (
          <Pressable
            key={n}
            testID={`target-${n}`}
            accessibilityRole="button"
            accessibilityLabel={t('pactTerms.targetOption', { count: n })}
            accessibilityState={{ selected: n === target }}
            onPress={() => setTarget(n)}
            style={[ui.chip, styles.target, n === target && ui.chipSelected]}
          >
            <Text style={[ui.label, n === target && ui.chipSelectedText]}>{String(n)}</Text>
          </Pressable>
        ))}
      </View>
      {sign.isError && <ErrorText>{t('pactTerms.signError')}</ErrorText>}
      <ActionButton
        label={t('pactTerms.sign')}
        onPress={() => target !== null && sign.mutate(target)}
        busy={sign.isPending}
        disabled={target === null}
      />
    </View>
  );
}

export default function PactTermsScreen(): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  const myId = useSession((s) => s.me?.id);
  const loadMe = useSession((s) => s.loadMe);
  const current = useCurrentPact();
  const back = () => (router.canGoBack() ? router.back() : router.replace('/'));

  let body: ReactElement;
  if (current.isPending) {
    body = <Skeleton label={t('loading')} variant="card" />;
  } else if (current.isError && current.data === undefined) {
    body = (
      <View style={ui.block}>
        <ErrorText>{t('pactTerms.loadError')}</ErrorText>
        <ActionButton label={t('retry')} onPress={() => void current.refetch()} secondary />
      </View>
    );
  } else if (current.pact === null) {
    // The guard removes this route without a pact; a pact that ended meanwhile goes back to Today.
    return <Redirect href="/" />;
  } else {
    const pact = current.pact;
    const { known, mine, partner, alone } = sides(pact, myId);
    const partnerName = partner?.display_name ?? null;
    const bothSigned = pact.status !== 'pending' || (mine?.signed_at != null && partner?.signed_at != null);
    let state: ReactElement;
    if (bothSigned) {
      state = (
        <View style={ui.block}>
          <Text style={ui.body}>{t('pactTerms.signed')}</Text>
          <ActionButton label={t('pactTerms.toToday')} onPress={() => router.replace('/')} />
        </View>
      );
    } else if (alone) {
      state = <Text style={ui.body}>{t('pactTerms.waitingJoin')}</Text>;
    } else if (!known) {
      state = (
        <View style={ui.block} testID="pact-me-unknown">
          <ErrorText>{t('pactTerms.meUnknown')}</ErrorText>
          <ActionButton label={t('retry')} onPress={() => void loadMe()} secondary />
        </View>
      );
    } else if (mine?.signed_at != null) {
      state = <Text style={ui.body}>{t('pactTerms.waitingSign', { partner: partnerName ?? t('pactTerms.partner') })}</Text>;
    } else {
      state = <SignForm pactId={pact.id} />;
    }
    body = (
      <>
        <Terms pact={pact} partnerName={partnerName} />
        {state}
      </>
    );
  }

  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('pactTerms.title')} onBack={back} underChrome />
      <ScrollView contentContainerStyle={styles.content}>{body}</ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
  row: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'baseline', gap: theme.space.s },

  targets: { flexDirection: 'row', flexWrap: 'wrap', gap: theme.space.s },
  target: { minWidth: MIN_TARGET, minHeight: MIN_TARGET, alignItems: 'center', justifyContent: 'center' },
});
