// Screen 22, Download my data (W11, wp9-retract-and-retention-mobile; AC-9.2, UX-SPEC 5). The API builds the zip in
// the request (services/api/cotraining/http/me.py:239-254), so there is no preparing state: the button is busy while
// the request runs, then the export is ready with its expiry, or expired. Nothing promises a link or a mail: none is
// sent. A new request within 60 minutes returns the same ready export (docs/DECISIONS.md W10 item 14 A3), so "Request
// again" never builds a second file inside that window. The file opens only through the injected port
// (export-file.ts); with no adapter, which is this slice, the panel says it cannot be opened in the app yet. The ready
// line sits in a polite live region and is announced on iOS. No polling and no `getExport` read.
import { type ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { accountErrorKind } from '../../lib/api/account';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { useExportFileOpener } from './export-file';
import { useRequestExport } from './queries';
import { EXPORT_TTL_HOURS } from './rules';
import { exportState, expiryText } from './view';

function errorKey(err: unknown): string {
  switch (accountErrorKind(err)) {
    case 'network':
      return 'accountData.export.offline';
    case 'unavailable':
      return 'accountData.export.unavailable';
    default:
      return 'accountData.export.error';
  }
}

export function DownloadDataPanel(): ReactElement {
  const { t, i18n } = useTranslation();
  const request = useRequestExport();
  const opener = useExportFileOpener();
  const data = request.data;
  const state = data === undefined ? null : exportState(data, new Date());
  const readyLine =
    data !== undefined && state === 'ready'
      ? t('accountData.export.ready', { until: expiryText(data.expires_at, i18n.language) })
      : null;
  useAnnounce(readyLine);

  return (
    <View style={ui.block} testID="account-export">
      <Text style={ui.body}>{t('accountData.export.note', { hours: EXPORT_TTL_HOURS })}</Text>
      {data !== undefined && readyLine !== null ? (
        <View style={ui.block} testID="account-export-ready">
          <Text style={ui.body} accessibilityLiveRegion="polite">
            {readyLine}
          </Text>
          {opener !== null ? (
            <View style={styles.wrap}>
              <ActionButton
                label={t('accountData.export.open')}
                onPress={() => void opener(data.export_id)}
                testID="account-export-open"
              />
            </View>
          ) : (
            <Text style={ui.body}>{t('accountData.export.notHere')}</Text>
          )}
        </View>
      ) : data !== undefined ? (
        <View style={ui.block} testID="account-export-expired">
          <Text style={ui.body} accessibilityLiveRegion="polite">
            {t('accountData.export.expired')}
          </Text>
          <View style={styles.wrap}>
            <ActionButton
              label={t('accountData.export.again')}
              busy={request.isPending}
              onPress={() => request.mutate()}
              secondary
              testID="account-export-again"
            />
          </View>
        </View>
      ) : request.error !== null ? (
        <View style={ui.block} testID="account-export-error">
          <ErrorText>{t(errorKey(request.error))}</ErrorText>
          <View style={styles.wrap}>
            <ActionButton
              label={t('retry')}
              busy={request.isPending}
              onPress={() => request.mutate()}
              secondary
              testID="account-export-retry"
            />
          </View>
        </View>
      ) : (
        <View style={styles.wrap}>
          <ActionButton
            label={t('accountData.export.action')}
            busy={request.isPending}
            onPress={() => request.mutate()}
            secondary
            testID="account-export-request"
          />
        </View>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: theme.space.s },
});
