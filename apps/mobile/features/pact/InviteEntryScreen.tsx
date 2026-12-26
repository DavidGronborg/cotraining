// The invite flow's entry (`/invite`, part of screen 3): create a pact and share its code, or enter or paste
// a code someone sent. The issued code lives in this screen's state only and is gone when it unmounts: the
// API shows a code once (docs/DECISIONS.md W4 pact-api decision 4). Sharing uses the system share sheet
// (react-native `Share`), never a `Modal`.
import { useRouter } from 'expo-router';
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ScrollView, Share, StyleSheet, Text, View } from 'react-native';

import { ScreenHeader } from '../../components/ScreenHeader';
import { useSession } from '../../lib/auth/session';
import { inviteLink, parseInviteInput } from '../../lib/pact/invite-link';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, Field, styles as ui } from '../auth/ui';
import { sides, useCreatePact, useCurrentPact, useIssueInvite } from './queries';
import { Skeleton } from './Skeleton';

type Failed = 'create' | 'issue' | null;

export default function InviteEntryScreen(): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  const myId = useSession((s) => s.me?.id);
  const pacts = useCurrentPact();
  const create = useCreatePact();
  const issue = useIssueInvite();
  const [code, setCode] = useState<string | null>(null);
  const [failed, setFailed] = useState<Failed>(null);
  const [input, setInput] = useState('');
  const [invalid, setInvalid] = useState(false);

  // A completed pact is history: the user may start a new pact beside it (renewal itself is AC-2.5's, later).
  const pact = pacts.pact !== null && pacts.pact.status === 'completed' ? null : pacts.pact;
  const alone = pact !== null && pact.status === 'pending' && sides(pact, myId).alone;
  const busy = create.isPending || issue.isPending;

  const issueFor = async (pactId: string) => {
    try {
      setCode((await issue.mutateAsync(pactId)).code);
    } catch {
      setFailed('issue');
    }
  };

  const start = async () => {
    setFailed(null);
    if (pact !== null) {
      await issueFor(pact.id);
      return;
    }
    let created;
    try {
      created = await create.mutateAsync();
    } catch {
      setFailed('create');
      return;
    }
    await issueFor(created.id);
  };

  const share = () => {
    if (code === null) return;
    void Share.share({ message: t('invite.shareMessage', { link: inviteLink(code) }) }).catch(() => undefined);
  };

  const open = () => {
    const found = parseInviteInput(input);
    setInvalid(found === null);
    if (found !== null) router.push(`/invite/${encodeURIComponent(found)}`);
  };

  const back = () => (router.canGoBack() ? router.back() : router.replace('/'));

  let offer: ReactElement | null;
  if (pacts.isPending) {
    offer = <Skeleton label={t('loading')} variant="card" />;
  } else if (pacts.isError && pacts.data === undefined) {
    offer = (
      <View style={ui.block}>
        <ErrorText>{t('invite.error.load')}</ErrorText>
        <ActionButton label={t('retry')} onPress={() => void pacts.refetch()} secondary />
      </View>
    );
  } else if (code !== null) {
    offer = (
      <View style={ui.block} testID="invite-code">
        <Text style={ui.label}>{t('invite.codeLabel')}</Text>
        <Text selectable style={styles.code}>
          {code}
        </Text>
        <Text style={ui.body}>{t('invite.codeOnce')}</Text>
        <ActionButton label={t('invite.share')} onPress={share} />
      </View>
    );
  } else if (pact === null || alone) {
    offer = (
      <View style={ui.block}>
        {failed !== null && <ErrorText>{t(failed === 'create' ? 'invite.error.create' : 'invite.error.issue')}</ErrorText>}
        <ActionButton
          label={failed !== null ? t('retry') : pact === null ? t('invite.create') : t('invite.share')}
          onPress={() => void start()}
          busy={busy}
        />
      </View>
    );
  } else {
    offer = <Text style={ui.body}>{t('invite.inPact')}</Text>;
  }

  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('invite.title')} onBack={back} underChrome />
      <ScrollView contentContainerStyle={styles.content} keyboardShouldPersistTaps="handled">
        <Text style={ui.body}>{t('invite.lead')}</Text>
        {offer}
        <View style={ui.block}>
          <Field
            label={t('invite.enterLabel')}
            value={input}
            onChangeText={(v) => {
              setInput(v);
              setInvalid(false);
            }}
            autoCapitalize="none"
            autoCorrect={false}
            onSubmitEditing={open}
          />
          {invalid && <ErrorText>{t('invite.invalid')}</ErrorText>}
          <ActionButton label={t('invite.open')} onPress={open} secondary />
        </View>
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
  code: { fontSize: theme.font.title, fontWeight: '700', color: theme.color.ink },
});
