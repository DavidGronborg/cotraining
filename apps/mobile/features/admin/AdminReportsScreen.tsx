// Screen 25, the admin queue (`/admin/reports`, W10 wp9-report-block-admin; AC-9.1, ARCHITECTURE 6). Hidden: it is
// linked from nowhere (a deep link only) and exists only while signed in (`app/_layout.tsx`). UX-SPEC: "no design
// effort beyond lists". Without a valid admin token it offers only the admin sign-in (Apple, Google, each behind its
// configuration); the token lives in memory for its lifetime (lib/auth/admin-session.ts). With one it lists report
// metadata, oldest due first: what kind of target, the reason, when it was filed, when it is due, an Overdue marker
// past the 24-hour target, On hold, and a closed report's outcome. Each open report can be closed (choose an outcome,
// then Close), and any report's target can be held or released. No names, no text, no media. A 404 on the queue read
// clears the admin token and shows the sign-in again; a 404 on a command is a gone report: the row shows the
// command-error line and the queue is read again, which signs out in turn if the claim is what went (W10 decision 13).
// Inline only: no sheet, no Modal.
import { type ReactElement, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { ScreenHeader } from '../../components/ScreenHeader';
import { type AdminReport, adminErrorKind, REPORT_OUTCOMES, type ReportOutcome } from '../../lib/api/admin';
import { useAdminSession, validAdminToken } from '../../lib/auth/admin-session';
import { appleAvailability, type ProviderAvailability, type ProviderResult, signInWithApple } from '../../lib/auth/providers/apple';
import { googleAvailability, useGoogleSignIn } from '../../lib/auth/providers/google';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, styles as ui } from '../auth/ui';
import { Skeleton } from '../pact/Skeleton';
import { nowMs } from '../plan/clock';
import { useNow } from '../plan/useNow';
import { useAdminCommand, useAdminReports, useAdminSignIn } from './queries';

const KINDS = ['profile', 'session'] as const;
const REASONS = ['harassment', 'unsafe', 'other'] as const;

function when(iso: string, language: string): string {
  return new Date(iso).toLocaleString(language, { dateStyle: 'short', timeStyle: 'short' });
}

function GoogleAdminButton({ busy, locked, onPress }: { busy: boolean; locked: boolean; onPress: (start: () => Promise<ProviderResult>) => void }) {
  const { t } = useTranslation();
  const google = useGoogleSignIn();
  return (
    <ActionButton
      label={t('admin.signInGoogle')}
      busy={busy}
      disabled={!google.ready || locked}
      secondary
      onPress={() => onPress(google.signIn)}
    />
  );
}

function SignIn({ expired }: { expired: boolean }): ReactElement {
  const { t } = useTranslation();
  const signIn = useAdminSignIn(nowMs);
  const [apple, setApple] = useState<ProviderAvailability | null>(null);
  const [failed, setFailed] = useState(false);
  const google = googleAvailability();

  useEffect(() => {
    let live = true;
    void appleAvailability().then((a) => {
      if (live) setApple(a);
    });
    return () => {
      live = false;
    };
  }, []);

  async function run(start: () => Promise<ProviderResult>) {
    setFailed(false);
    try {
      const result = await start();
      if (result.kind === 'cancelled') return;
      await signIn.mutateAsync(result.credential);
    } catch {
      setFailed(true);
    }
  }

  return (
    <View style={ui.block} testID="admin-sign-in">
      {expired && <Text style={ui.body}>{t('admin.expired')}</Text>}
      <Text style={ui.body}>{t('admin.signInLead')}</Text>
      {apple === 'ready' && (
        <ActionButton
          label={t('admin.signInApple')}
          busy={signIn.isPending}
          disabled={signIn.isPending}
          onPress={() => void run(signInWithApple)}
          testID="admin-apple"
        />
      )}
      {google === 'ready' && (
        <GoogleAdminButton busy={signIn.isPending} locked={signIn.isPending} onPress={(start) => void run(start)} />
      )}
      {apple !== null && apple !== 'ready' && google !== 'ready' && <Text style={ui.label}>{t('admin.notSetUp')}</Text>}
      {failed && <ErrorText>{t('admin.signInFailed')}</ErrorText>}
    </View>
  );
}

function OutcomeRow({
  reportId,
  outcome,
  checked,
  onPress,
}: {
  reportId: string;
  outcome: ReportOutcome;
  checked: boolean;
  onPress: () => void;
}) {
  const { t } = useTranslation();
  const label = t(`admin.outcome.${outcome}`);
  return (
    <Pressable
      accessibilityRole="radio"
      accessibilityLabel={label}
      accessibilityState={{ checked }}
      onPress={onPress}
      style={ui.checkRow}
      testID={`admin-outcome-${reportId}-${outcome}`}
    >
      <View style={[ui.box, styles.round, checked && ui.boxChecked]} />
      <Text style={[ui.body, ui.shrink]}>{label}</Text>
    </Pressable>
  );
}

function ReportRow({ report, token, onSignedOut }: { report: AdminReport; token: string; onSignedOut: () => void }) {
  const { t, i18n } = useTranslation();
  const command = useAdminCommand(token);
  const [outcome, setOutcome] = useState<ReportOutcome | null>(null);
  const kind = (KINDS as readonly string[]).includes(report.target_kind) ? report.target_kind : 'profile';
  const reason = (REASONS as readonly string[]).includes(report.reason) ? report.reason : 'other';
  const open = report.status === 'open';
  const errorKind = command.error === null ? null : adminErrorKind(command.error, 'command');

  useEffect(() => {
    if (errorKind === 'signed-out') onSignedOut();
  }, [errorKind, onSignedOut]);

  return (
    <View style={[ui.block, styles.row]} testID={`admin-report-${report.id}`}>
      <Text style={ui.body} accessibilityRole="header">
        {t('admin.row', { kind: t(`admin.kind.${kind}`), reason: t(`report.reason.${reason}`) })}
      </Text>
      <Text style={ui.label}>{t('admin.filed', { time: when(report.created_at, i18n.language) })}</Text>
      {open && <Text style={ui.label}>{t('admin.due', { time: when(report.due_at, i18n.language) })}</Text>}
      {open && report.overdue && (
        <Text style={[ui.body, ui.error]} testID={`admin-overdue-${report.id}`}>
          {t('admin.overdue')}
        </Text>
      )}
      {report.on_hold && (
        <Text style={ui.body} testID={`admin-on-hold-${report.id}`}>
          {t('admin.onHold')}
        </Text>
      )}
      {!open && (
        <Text style={ui.label}>
          {report.outcome === 'no_action' || report.outcome === 'action_taken'
            ? `${t('admin.closed')} · ${t(`admin.outcome.${report.outcome}`)}`
            : t('admin.closed')}
        </Text>
      )}
      {open && (
        <View accessibilityRole="radiogroup" accessibilityLabel={t('admin.outcomeLabel')} style={ui.block}>
          {REPORT_OUTCOMES.map((o) => (
            <OutcomeRow key={o} reportId={report.id} outcome={o} checked={outcome === o} onPress={() => setOutcome(o)} />
          ))}
        </View>
      )}
      <View style={styles.wrap}>
        {open && (
          <ActionButton
            label={t('admin.close')}
            disabled={outcome === null}
            busy={command.isPending}
            onPress={() => {
              if (outcome !== null) command.mutate({ kind: 'close', reportId: report.id, outcome });
            }}
            testID={`admin-close-${report.id}`}
          />
        )}
        <ActionButton
          label={t(report.on_hold ? 'admin.release' : 'admin.hold')}
          busy={command.isPending}
          onPress={() => command.mutate({ kind: report.on_hold ? 'release' : 'hold', reportId: report.id })}
          secondary
          testID={`admin-hold-${report.id}`}
        />
      </View>
      {errorKind !== null && errorKind !== 'signed-out' && <ErrorText>{t('admin.commandError')}</ErrorText>}
    </View>
  );
}

function Queue({ token, onSignedOut }: { token: string; onSignedOut: () => void }): ReactElement {
  const { t } = useTranslation();
  const query = useAdminReports(token);
  const errorKind = query.error === null ? null : adminErrorKind(query.error, 'queue');

  useEffect(() => {
    if (errorKind === 'signed-out') onSignedOut();
  }, [errorKind, onSignedOut]);

  if (query.isPending) {
    return (
      <View testID="admin-loading">
        <Skeleton label={t('loading')} variant="card" />
      </View>
    );
  }
  if (query.data === undefined) {
    return (
      <View style={ui.block} testID="admin-error">
        <ErrorText>{t('admin.loadError')}</ErrorText>
        <ActionButton label={t('retry')} onPress={() => void query.refetch()} secondary />
      </View>
    );
  }
  if (query.data.length === 0) {
    return (
      <Text style={ui.body} testID="admin-empty">
        {t('admin.empty')}
      </Text>
    );
  }
  return (
    <View style={ui.block} testID="admin-queue">
      {query.data.map((report) => (
        <ReportRow key={report.id} report={report} token={token} onSignedOut={onSignedOut} />
      ))}
    </View>
  );
}

export default function AdminReportsScreen(): ReactElement {
  const { t } = useTranslation();
  const now = useNow();
  const held = useAdminSession((s) => s.token);
  const expiresAt = useAdminSession((s) => s.expiresAt);
  const clear = useAdminSession((s) => s.clear);
  const token = validAdminToken({ token: held, expiresAt }, now);

  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('admin.title')} underChrome />
      <ScrollView contentContainerStyle={styles.content} testID="admin">
        {token === null ? <SignIn expired={held !== null} /> : <Queue token={token} onSignedOut={clear} />}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
  wrap: { flexDirection: 'row', flexWrap: 'wrap', gap: theme.space.s },
  round: { borderRadius: theme.space.l },
  row: { borderTopWidth: 1, borderTopColor: theme.color.inkSoft, paddingTop: theme.space.m },
});
