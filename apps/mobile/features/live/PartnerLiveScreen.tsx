// Screen 15, the partner live view (`/partner`; W16b, wp4-mobile-live-client; AC-4.13, UX-SPEC 6 row 15). The route
// exists only with a pact (`hasPact` in app/_layout.tsx, AC-8.5); Today's LiveLink opens it. It says whether my partner
// is training now, from the current week as REST answers it; while the pact is active and has a partner, the live
// channel (useLive) makes the screen read the week again as the partner's session changes, so it follows a start or an
// end within seconds. Snaps are not shown yet: PartnerSnaps is the named seam the media slice fills
// (features/live/snaps.ts), and it draws nothing today.
//
// States: a skeleton while the week loads; an error with Retry ("Couldn't load Mette's session."); idle ("Mette isn't
// training now", with her next slot when there is one); live ("Mette is training now", with the start time); alone in
// the pact, a plain line and no socket. A socket lost for 5 s adds a small "Reconnecting" line (row 9), never a
// spinner, motion or announcement; a channel that ended for good adds "Live updates have stopped." with a Resume key
// (rework round 2). Inline states only, no sheet and no Modal: the camera-live pill stays visible.
import { useRouter } from 'expo-router';
import { type ReactElement, type ReactNode } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { ScreenHeader } from '../../components/ScreenHeader';
import { useSession } from '../../lib/auth/session';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { sides, useCurrentPact } from '../pact/queries';
import { Skeleton } from '../pact/Skeleton';
import { useCurrentWeek } from '../plan/queries';
import { useNow } from '../plan/useNow';
import { slotText } from '../plan/week';
import { PartnerSnaps } from './PartnerSnaps';
import { partnerSnaps } from './snaps';
import { type Live, useLive } from './useLive';
import { partnerView } from './view';

/** The channel's notices; the states that open no socket pass none. */
function Shell({ children, live }: { children: ReactNode; live?: Live }): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  const back = () => (router.canGoBack() ? router.back() : router.replace('/'));
  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('live.title')} onBack={back} underChrome />
      <ScrollView contentContainerStyle={styles.content}>
        {children}
        {live?.reconnecting === true && (
          <Text style={[ui.body, styles.soft]} testID="partner-reconnecting">
            {t('live.reconnecting')}
          </Text>
        )}
        {live?.stopped === true && (
          <View style={ui.block} testID="partner-stopped">
            <Text style={[ui.body, styles.soft]}>{t('live.stopped')}</Text>
            <ActionButton label={t('live.resume')} onPress={live.resume} secondary testID="partner-resume" />
          </View>
        )}
      </ScrollView>
    </View>
  );
}

export default function PartnerLiveScreen(): ReactElement {
  const { t, i18n } = useTranslation();
  const me = useSession((s) => s.me);
  const { pact } = useCurrentPact();
  const partner = pact === null ? undefined : sides(pact, me?.id).partner;
  // A session can be live only in an active pact with a partner: only then is the week read and the socket opened.
  const watching = pact !== null && pact.status === 'active' && partner !== undefined;
  const pactId = watching ? pact.id : undefined;
  const week = useCurrentWeek(pactId, watching);
  const live = useLive(pactId);
  const now = useNow();
  const name = partner?.display_name ?? t('today.partner');

  if (pact === null) {
    return (
      <Shell>
        <View testID="partner-loading-pact">
          <Skeleton label={t('loading')} variant="card" />
        </View>
      </Shell>
    );
  }

  if (partner === undefined) {
    return (
      <Shell>
        <Text style={ui.body} testID="partner-alone">
          {t('live.alone')}
        </Text>
      </Shell>
    );
  }

  if (!watching) {
    return (
      <Shell>
        <Text style={ui.body} testID="partner-idle">
          {t('live.idle', { name })}
        </Text>
      </Shell>
    );
  }

  if (week.data === undefined) {
    if (week.isError) {
      return (
        <Shell live={live}>
          <View style={ui.block} testID="partner-error">
            <ErrorText>{t('live.error', { name })}</ErrorText>
            <ActionButton label={t('retry')} onPress={() => void week.refetch()} secondary testID="partner-retry" />
          </View>
        </Shell>
      );
    }
    return (
      <Shell live={live}>
        <View testID="partner-loading">
          <Skeleton label={t('loading')} variant="card" />
        </View>
      </Shell>
    );
  }

  const view = partnerView(week.data, partner.user_id, now);

  if (view.kind === 'live') {
    const lines = [t('live.training', { name })];
    if (view.session.started_at !== null) {
      const time = new Date(view.session.started_at).toLocaleTimeString(i18n.language, {
        hour: '2-digit',
        minute: '2-digit',
        timeZone: pact.timezone,
      });
      lines.push(t('live.started', { time }));
    }
    return (
      <Shell live={live}>
        <View accessible accessibilityLabel={lines.join('. ')} style={styles.status} testID="partner-live">
          {lines.map((line, i) => (
            <Text key={line} style={i === 0 ? ui.title : ui.body}>
              {line}
            </Text>
          ))}
        </View>
        <PartnerSnaps items={partnerSnaps(view.session.id)} />
      </Shell>
    );
  }

  const lines = [t('live.idle', { name })];
  if (view.next !== undefined) lines.push(t('live.next', { slot: slotText(view.next.slot_start_at, pact.timezone, i18n.language) }));
  return (
    <Shell live={live}>
      <View accessible accessibilityLabel={lines.join('. ')} style={styles.status} testID="partner-idle">
        {lines.map((line) => (
          <Text key={line} style={ui.body}>
            {line}
          </Text>
        ))}
      </View>
    </Shell>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
  status: { gap: theme.space.s },
  soft: { color: theme.color.inkSoft },
});
