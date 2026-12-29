// Screen 23, Report (W10, wp9-report-block-admin; AC-9.1, UX-SPEC 8): inline, never a sheet or a Modal, so the
// camera-live pill stays visible. "Report" opens the panel in place: the question names the person, the reasons are
// radio rows (a closed list of codes, no free text, THREAT-MODEL T13), and the consequence is stated before the
// confirm. Cancel comes first and nothing is preselected or focused; "Report" stays disabled until a reason is
// chosen (UX-SPEC 8: destructive actions name the action, state the consequence, never auto-focus the destroy
// choice). The report goes to the admin queue; the person reported is never told. A done line replaces the panel.
import { type ReactElement, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { REPORT_REASONS, type ReportReason, reportErrorKind, type ReportTargetKind } from '../../lib/api/report';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { useFileReport } from './queries';

function ReasonRow({
  label,
  checked,
  onPress,
  testID,
}: {
  label: string;
  checked: boolean;
  onPress: () => void;
  testID: string;
}): ReactElement {
  return (
    <Pressable
      accessibilityRole="radio"
      accessibilityLabel={label}
      accessibilityState={{ checked }}
      onPress={onPress}
      style={ui.checkRow}
      testID={testID}
    >
      <View style={[ui.box, styles.round, checked && ui.boxChecked]} />
      <Text style={[ui.body, ui.shrink]}>{label}</Text>
    </Pressable>
  );
}

export function ReportPanel({
  targetKind,
  targetId,
  name,
}: {
  targetKind: ReportTargetKind;
  targetId: string;
  /** The person the report is about, as the screen shows them. */
  name: string;
}): ReactElement {
  const { t } = useTranslation();
  const report = useFileReport();
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState<ReportReason | null>(null);
  const [done, setDone] = useState(false);
  useAnnounce(done ? t('report.done') : null);

  if (done) {
    return (
      <Text style={ui.label} accessibilityLiveRegion="polite" testID="report-done">
        {t('report.done')}
      </Text>
    );
  }
  if (!open) {
    return (
      <View style={styles.wrap}>
        <ActionButton label={t('report.action')} onPress={() => setOpen(true)} secondary testID="report-open" />
      </View>
    );
  }

  const kind = report.error === null ? null : reportErrorKind(report.error);
  const error = kind === null ? null : t(kind === 'network' ? 'report.offline' : kind === 'gone' ? 'report.gone' : 'report.error');

  return (
    <View style={ui.block} testID="report-panel">
      <Text style={ui.body}>{t(targetKind === 'session' ? 'report.titleSession' : 'report.title', { name })}</Text>
      <View accessibilityRole="radiogroup" accessibilityLabel={t('report.reasonLabel')} style={ui.block}>
        <Text style={ui.label}>{t('report.reasonLabel')}</Text>
        {REPORT_REASONS.map((code) => (
          <ReasonRow
            key={code}
            label={t(`report.reason.${code}`)}
            checked={reason === code}
            onPress={() => setReason(code)}
            testID={`report-reason-${code}`}
          />
        ))}
      </View>
      <Text style={ui.label}>{t('report.consequence', { name })}</Text>
      <View style={styles.wrap}>
        <ActionButton
          label={t('report.cancel')}
          onPress={() => {
            report.reset();
            setReason(null);
            setOpen(false);
          }}
          secondary
          testID="report-cancel"
        />
        <ActionButton
          label={t('report.action')}
          busy={report.isPending}
          disabled={reason === null}
          onPress={() => {
            if (reason === null) return;
            report.mutate(
              { target_kind: targetKind, target_id: targetId, reason },
              { onSuccess: () => setDone(true) },
            );
          }}
          testID="report-confirm"
        />
      </View>
      {error !== null && <ErrorText>{error}</ErrorText>}
    </View>
  );
}

const styles = StyleSheet.create({
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: theme.space.s },
  round: { borderRadius: theme.space.l },
});
