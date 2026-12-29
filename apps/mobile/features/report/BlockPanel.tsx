// Screen 23, Block (W10, wp9-report-block-admin; AC-9.1, UX-SPEC 8): inline, never a sheet or a Modal. "Block" opens
// the confirmation in place, in the decided words ("Block Mette? This ends your pact and your streak. Mette isn't told
// why.", UX-SPEC 8); "Keep pact" comes first and nothing is focused, and "Block" names the action. A block ends the
// pact silently (the partner is not pushed) and ends a live session. Afterwards a done line replaces the panel and
// says Report is still open (review F-M2: a member who blocks first can still report): the Report beside it files a
// profile report on the person blocked, which the API accepts through the block. "Done" (or leaving the screen) reads
// the pacts list again, so the pact routes close (`hasPact`, AC-8.5); Done goes to Today.
import { useRouter } from 'expo-router';
import { type ReactElement, useEffect, useRef, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { pactErrorKind } from '../../lib/api/pact';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { useBlockPartner, useLeaveBlockedPact } from './queries';

export function BlockPanel({ pactId, name }: { pactId: string; name: string }): ReactElement {
  const { t } = useTranslation();
  const router = useRouter();
  const block = useBlockPartner(pactId);
  const leave = useLeaveBlockedPact(pactId);
  const [open, setOpen] = useState(false);
  const blocked = block.isSuccess;
  useAnnounce(blocked ? t('block.done', { name }) : null);

  // Leaving the screen after a block without pressing Done still drops the ended pact.
  const left = useRef(false);
  useEffect(() => {
    if (!blocked) return undefined;
    return () => {
      if (!left.current) void leave();
    };
  }, [blocked, leave]);

  if (blocked) {
    return (
      <View style={ui.block} testID="block-done">
        <Text style={ui.label} accessibilityLiveRegion="polite">
          {t('block.done', { name })}
        </Text>
        <View style={styles.wrap}>
          <ActionButton
            label={t('block.finish')}
            onPress={() => {
              left.current = true;
              void leave();
              router.replace('/');
            }}
            secondary
            testID="block-finish"
          />
        </View>
      </View>
    );
  }
  if (!open) {
    return (
      <View style={styles.wrap}>
        <ActionButton label={t('block.action')} onPress={() => setOpen(true)} secondary testID="block-open" />
      </View>
    );
  }
  const offline = block.error !== null && pactErrorKind(block.error) === 'network';
  return (
    <View style={ui.block} testID="block-panel">
      <Text style={ui.body}>{t('block.confirm', { name })}</Text>
      <View style={styles.wrap}>
        <ActionButton
          label={t('block.keep')}
          onPress={() => {
            block.reset();
            setOpen(false);
          }}
          secondary
          testID="block-keep"
        />
        <ActionButton
          label={t('block.action')}
          busy={block.isPending}
          onPress={() => block.mutate()}
          testID="block-confirm"
        />
      </View>
      {block.error !== null && <ErrorText>{t(offline ? 'block.offline' : 'block.error')}</ErrorText>}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: theme.space.s },
});
