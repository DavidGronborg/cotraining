// Screen 22, Settings (`/settings`), as a shell: the language (saved to /v1/me through the session's typed
// `updateProfile`), a link to the profile for name and timezone, the policy pages, the data section and sign-out.
// The data section (Download my data and Delete my account, features/account/) came with WP9 in W11 (slice
// wp9-retract-and-retention-mobile). The Notifications section came with WP7 in W14b (slice wp7-push-client): one
// state line and at most one row, Turn on (the app's only notification permission ask, lib/push/permission.ts) or
// Open settings after a refusal; `SettingsScreen.test.tsx` fails if push copy renders anywhere else. Quiet hours and
// per-kind switches wait for a preferences API; nothing here reads `me.devices`.
// States per UX-SPEC 5: loading and an error or offline profile read with Retry,
// "Couldn't save. Retry." on a failed save, and the saved confirmation as inline text in a polite live region,
// never a Modal or a sheet (the camera-live pill must stay visible: components/modal-guard.test.ts).
// Accessibility (slice wp8-a11y-pass-1): the section titles are headers, the policy rows and the profile link reach
// 44 pt by `minHeight` (the shared `linkTarget`; never `hitSlop`, which the platform clips), the chips through the shared chip style, the saved line is announced on iOS, and the
// loading row reads as one progress element.
import { type ReactElement, useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ActivityIndicator, Linking, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { ScreenHeader } from '../../components/ScreenHeader';
import type { Me, MePatch } from '../../lib/api/me';
import { type Outcome, useSession } from '../../lib/auth/session';
import { LOCALES, type Locale } from '../../lib/i18n';
import { openSystemSettings } from '../../lib/push/permission';
import { usePushStore } from '../../lib/push/store';
import { theme } from '../../lib/theme';
import { DeleteAccountPanel } from '../account/DeleteAccountPanel';
import { DownloadDataPanel } from '../account/DownloadDataPanel';
import { ActionButton, ErrorText, TextLink, styles as ui } from '../auth/ui';
import { type PolicyKind, policyLink } from './policy-links';

const POLICIES: readonly PolicyKind[] = ['privacy', 'terms'];

function isLocale(value: string): value is Locale {
  return (LOCALES as readonly string[]).includes(value);
}

/** The profile's language; for a locale the app has no catalogue for, the language the app shows, as
 * `session.applyMe` keeps it, so the chips never disagree with the screen. */
export function asLocale(value: string, shown: string): Locale {
  if (isLocale(value)) return value;
  return isLocale(shown) ? shown : 'da';
}

function PolicyRow({ kind, locale }: { kind: PolicyKind; locale: Locale }): ReactElement {
  const { t } = useTranslation();
  const url = policyLink(kind, locale);
  const label = t(`settings.${kind}`);
  if (url === undefined) {
    return (
      <Pressable
        testID={`settings-policy-${kind}`}
        accessibilityRole="link"
        accessibilityLabel={`${label}, ${t('settings.notPublished')}`}
        accessibilityState={{ disabled: true }}
        disabled
        style={[ui.block, ui.linkTarget]}
      >
        <Text style={ui.label}>{label}</Text>
        <Text style={ui.label}>{t('settings.notPublished')}</Text>
      </Pressable>
    );
  }
  return (
    <Pressable
      testID={`settings-policy-${kind}`}
      accessibilityRole="link"
      accessibilityLabel={label}
      onPress={() => void Linking.openURL(url)}
      style={[ui.block, ui.linkTarget]}
    >
      <Text style={ui.link}>{label}</Text>
    </Pressable>
  );
}

/** Screen 22's Notifications section (WP7): the permission in words, and the one thing the user can do about it. */
function NotificationsSection(): ReactElement {
  const { t } = useTranslation();
  const permission = usePushStore((s) => s.permission);
  const ask = usePushStore((s) => s.ask);
  const [asking, setAsking] = useState(false);
  // null until the push lifecycle's first read (lib/push/PushLifecycle.tsx): the header alone, no guess.
  const state = permission;
  const turnOn = async () => {
    setAsking(true);
    try {
      await ask();
    } finally {
      setAsking(false);
    }
  };
  return (
    <View style={ui.block} testID="settings-push">
      <Text style={ui.label} accessibilityRole="header">
        {t('push.section')}
      </Text>
      {state !== null ? (
        <Text testID="settings-push-state" accessibilityLiveRegion="polite" accessibilityRole="text" style={ui.body}>
          {t(`push.state.${state}`)}
        </Text>
      ) : null}
      {state === 'undetermined' ? (
        <Pressable
          testID="settings-push-turn-on"
          accessibilityRole="button"
          accessibilityLabel={t('push.turnOn')}
          accessibilityState={{ disabled: asking }}
          disabled={asking}
          onPress={() => void turnOn()}
          style={[ui.block, ui.linkTarget]}
        >
          <Text style={ui.link}>{t('push.turnOn')}</Text>
        </Pressable>
      ) : null}
      {state === 'denied' || state === 'blocked' ? (
        <Pressable
          testID="settings-push-open-settings"
          accessibilityRole="link"
          accessibilityLabel={t('push.openSettings')}
          onPress={() => void openSystemSettings()}
          style={[ui.block, ui.linkTarget]}
        >
          <Text style={ui.link}>{t('push.openSettings')}</Text>
        </Pressable>
      ) : null}
    </View>
  );
}

function SettingsBody({ me }: { me: Me }): ReactElement {
  const { t, i18n } = useTranslation();
  const updateProfile = useSession((s) => s.updateProfile);
  const signOut = useSession((s) => s.signOut);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<'saved' | 'failed' | null>(null);
  const [lastPatch, setLastPatch] = useState<MePatch | null>(null);
  const locale = asLocale(me.locale, i18n.language);
  useAnnounce(result === 'saved' ? t('settings.saved') : null);

  const save = async (patch: MePatch) => {
    setBusy(true);
    setResult(null);
    setLastPatch(patch);
    const outcome: Outcome = await updateProfile(patch);
    setBusy(false);
    setResult(outcome.ok ? 'saved' : 'failed');
  };

  return (
    <>
      <View style={ui.block}>
        <Text style={ui.label} accessibilityRole="header">
          {t('settings.language')}
        </Text>
        <View style={ui.row}>
          {LOCALES.map((l) => (
            <Pressable
              key={l}
              accessibilityRole="button"
              accessibilityLabel={t(`home.language.${l}`)}
              accessibilityState={{ selected: l === locale, disabled: busy }}
              disabled={busy}
              onPress={() => {
                if (l !== locale) void save({ locale: l });
              }}
              style={[ui.chip, l === locale && ui.chipSelected]}
            >
              <Text style={[ui.label, l === locale && ui.chipSelectedText]}>{t(`home.language.${l}`)}</Text>
            </Pressable>
          ))}
        </View>
      </View>
      {result === 'saved' ? (
        <Text
          testID="settings-saved"
          accessibilityLiveRegion="polite"
          accessibilityRole="text"
          style={[ui.body, ui.ok]}
        >
          {t('settings.saved')}
        </Text>
      ) : null}
      {result === 'failed' && lastPatch !== null ? (
        <View style={ui.block} testID="settings-save-error">
          <ErrorText>{t('settings.saveError')}</ErrorText>
          <ActionButton label={t('retry')} secondary busy={busy} onPress={() => void save(lastPatch)} />
        </View>
      ) : null}
      <TextLink href="/profile" label={t('settings.profile')} testID="settings-profile" />
      <NotificationsSection />
      <View style={ui.block}>
        <Text style={ui.label} accessibilityRole="header">
          {t('settings.policies')}
        </Text>
        {POLICIES.map((kind) => (
          <PolicyRow key={kind} kind={kind} locale={locale} />
        ))}
      </View>
      <View style={ui.block} testID="settings-data">
        <Text style={ui.label} accessibilityRole="header">
          {t('accountData.title')}
        </Text>
        <Text style={ui.body}>{t('accountData.intro')}</Text>
        <DownloadDataPanel />
        <DeleteAccountPanel />
      </View>
      <ActionButton label={t('profile.signOut')} secondary disabled={busy} onPress={() => void signOut()} />
    </>
  );
}

export default function SettingsScreen(): ReactElement {
  const { t } = useTranslation();
  const me = useSession((s) => s.me);
  const loadMe = useSession((s) => s.loadMe);
  const [failure, setFailure] = useState<'offline' | 'error' | null>(null);

  const read = () => {
    setFailure(null);
    return loadMe().then((o) => {
      if (!o.ok) setFailure(o.kind === 'network' ? 'offline' : 'error');
    });
  };

  useEffect(() => {
    if (me !== null) return;
    let live = true;
    void loadMe().then((o) => {
      if (live && !o.ok) setFailure(o.kind === 'network' ? 'offline' : 'error');
    });
    return () => {
      live = false;
    };
  }, [me, loadMe]);

  return (
    <View style={styles.fill}>
      <ScreenHeader title={t('settings.title')} underChrome />
      <ScrollView contentContainerStyle={styles.content} testID="settings">
        {me !== null ? (
          <SettingsBody me={me} />
        ) : failure !== null ? (
          <View style={ui.block} testID={failure === 'offline' ? 'settings-offline' : 'settings-error'}>
            <ErrorText>{t(failure === 'offline' ? 'settings.offline' : 'settings.loadError')}</ErrorText>
            <ActionButton label={t('retry')} secondary onPress={() => void read()} />
          </View>
        ) : (
          <View style={ui.row} accessible accessibilityRole="progressbar" accessibilityLabel={t('settings.loading')}>
            <ActivityIndicator color={theme.color.inkSoft} />
            <Text style={[ui.body, ui.shrink]}>{t('settings.loading')}</Text>
          </View>
        )}
      </ScrollView>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { flex: 1, backgroundColor: theme.color.ground },
  content: { padding: theme.space.l, gap: theme.space.l },
});
