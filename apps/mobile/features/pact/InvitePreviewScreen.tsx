// Screen 3, the invite preview (`/invite/[code]`, AC-2.2): who invites, their reliability and the proposed
// terms, then Accept. States per UX-SPEC 5: a skeleton of the inviter card while loading; an unknown,
// expired or used code says so and asks for a new link; a conflict on Accept (a third person, a used code)
// shows the same words and never who used it; a failed load says so with Retry.
import { Redirect, useLocalSearchParams, useRouter } from 'expo-router';
import { type ReactElement, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, StyleSheet, Text, View } from 'react-native';

import { ScreenHeader } from '../../components/ScreenHeader';
import { pactErrorKind } from '../../lib/api/pact';
import { usePendingInvite } from '../../lib/pact/pending-invite';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { useAcceptInvite, useCurrentPact, useInvitePreview } from './queries';
import { RELIABILITY_SCALE } from './rules';
import { Skeleton } from './Skeleton';

export default function InvitePreviewScreen(): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  const params = useLocalSearchParams<{ code?: string | string[] }>();
  const code = typeof params.code === 'string' ? params.code : '';
  const preview = useInvitePreview(code);
  const accept = useAcceptInvite(code);

  // This screen now holds the code; the layout must not open it a second time.
  useEffect(() => {
    usePendingInvite.getState().take();
  }, []);

  const current = useCurrentPact();
  const onAccept = () => accept.mutate();

  const back = () => (router.canGoBack() ? router.back() : router.replace('/'));
  const acceptKind = accept.isError ? pactErrorKind(accept.error) : null;
  // A used code and a third person's accept read the same as an expired code (AC-2.2): nobody is named.
  const gone =
    (preview.isError && pactErrorKind(preview.error) === 'expired') || acceptKind === 'expired' || acceptKind === 'conflict';

  // Joined: go to the terms once the pacts list holds the pact, so the root layout's hasPact guard has
  // already added the route (a navigation in the same tick as the mutation could beat the guard).
  // It must be the joined pact itself: a user who already held a pact would otherwise be sent on at once.
  if (accept.isSuccess && current.pact?.id === accept.data.id) return <Redirect href="/pact/terms" />;

  let body: ReactElement;
  if (code.length === 0 || gone) {
    body = <ErrorText>{t('invite.preview.expired')}</ErrorText>;
  } else if (preview.isPending) {
    body = <Skeleton label={t('loading')} variant="card" />;
  } else if (preview.isError) {
    const tooMany = pactErrorKind(preview.error) === 'too-many';
    body = (
      <View style={ui.block}>
        <ErrorText>{t(tooMany ? 'invite.preview.tooMany' : 'invite.preview.error')}</ErrorText>
        <ActionButton label={t('retry')} onPress={() => void preview.refetch()} secondary />
      </View>
    );
  } else {
    const p = preview.data;
    body = (
      <View style={ui.block} testID="invite-preview">
        <Text style={ui.label}>{t('invite.preview.invitedBy')}</Text>
        <Text style={styles.name}>{p.inviter_display_name ?? t('invite.preview.notSet')}</Text>
        <Text style={ui.body}>{t('invite.preview.reliability', { score: p.reliability, scale: RELIABILITY_SCALE })}</Text>
        <Text style={ui.body}>{t('invite.preview.length', { weeks: t('pact.weeks', { count: p.terms.length_weeks }) })}</Text>
        <Text style={ui.body}>
          {p.terms.forfeit_text !== null && p.terms.forfeit_text.length > 0
            ? t('invite.preview.forfeit', { text: p.terms.forfeit_text })
            : t('invite.preview.noForfeit')}
        </Text>
        {acceptKind !== null && <ErrorText>{t('invite.preview.acceptError')}</ErrorText>}
        <ActionButton label={t('invite.preview.accept')} onPress={onAccept} busy={accept.isPending} />
      </View>
    );
  }

  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('invite.preview.title')} onBack={back} underChrome />
      <ScrollView contentContainerStyle={styles.content}>{body}</ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
  name: { fontSize: theme.font.title, fontWeight: '700', color: theme.color.ink },
});
