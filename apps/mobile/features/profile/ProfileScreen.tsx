// The profile (AC-1.4): display name, language and timezone, read from and saved to /v1/me, and sign-out.
// Save sends only the fields that changed. An unknown timezone (422) is shown and the saved value stays
// on screen. No device section: devices register with a push token from WP7 (W4 decision 9).
// Accessibility (slice wp8-a11y-pass-1): the language chips are named, the saved line is a polite live region and is
// announced on iOS, and the loading row reads as one progress element.
import { useEffect, useState } from 'react';
import { useTranslation } from 'react-i18next';
import { ActivityIndicator, Pressable, Text, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import type { Me, MePatch } from '../../lib/api/me';
import { deviceTimeZone } from '../../lib/auth/device-zone';
import { useSession } from '../../lib/auth/session';
import { LOCALES, type Locale } from '../../lib/i18n';
import { theme } from '../../lib/theme';
import { ActionButton, ErrorText, Field, Screen, styles } from '../auth/ui';

/** The API's display name limit (W3 decision 15). */
const DISPLAY_NAME_MAX = 50;

type Message = 'profile.saved' | 'profile.error.timezone' | 'profile.error.save';

function ProfileForm({ me }: { me: Me }) {
  const { t } = useTranslation();
  const updateProfile = useSession((s) => s.updateProfile);
  const signOut = useSession((s) => s.signOut);
  const [displayName, setDisplayName] = useState(me.display_name ?? '');
  const [timezone, setTimezone] = useState(me.timezone);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<Message | null>(null);
  useAnnounce(message === 'profile.saved' ? t(message) : null);

  const save = async (patch: MePatch, onInvalid?: () => void) => {
    if (Object.keys(patch).length === 0) return;
    setBusy(true);
    setMessage(null);
    const outcome = await updateProfile(patch);
    setBusy(false);
    if (outcome.ok) {
      setMessage('profile.saved');
    } else if (outcome.kind === 'invalid' && onInvalid !== undefined) {
      onInvalid();
    } else {
      setMessage('profile.error.save');
    }
  };

  const onSave = () => {
    const patch: MePatch = {};
    const name = displayName.trim();
    if (name !== (me.display_name ?? '') && name.length > 0) patch.display_name = name;
    const zone = timezone.trim();
    if (zone !== me.timezone && zone.length > 0) patch.timezone = zone;
    void save(patch, () => {
      setMessage('profile.error.timezone');
      setTimezone(me.timezone);
    });
  };

  const onLanguage = (locale: Locale) => {
    if (locale !== me.locale) void save({ locale });
  };

  const zone = deviceTimeZone();

  return (
    <>
      <Field
        label={t('profile.displayName')}
        value={displayName}
        onChangeText={setDisplayName}
        maxLength={DISPLAY_NAME_MAX}
        placeholder={t('profile.displayNameEmpty')}
        placeholderTextColor={theme.color.inkSoft}
      />
      <View style={styles.block}>
        <Text style={styles.label}>{t('profile.language')}</Text>
        <View style={styles.row}>
          {LOCALES.map((l) => (
            <Pressable
              key={l}
              accessibilityRole="button"
              accessibilityLabel={t(`home.language.${l}`)}
              accessibilityState={{ selected: l === me.locale, disabled: busy }}
              disabled={busy}
              onPress={() => onLanguage(l)}
              style={[styles.chip, l === me.locale && styles.chipSelected]}
            >
              <Text style={[styles.label, l === me.locale && styles.chipSelectedText]}>
                {t(`home.language.${l}`)}
              </Text>
            </Pressable>
          ))}
        </View>
      </View>
      <Field
        label={t('profile.timezone')}
        value={timezone}
        onChangeText={setTimezone}
        autoCapitalize="none"
        autoCorrect={false}
      />
      {zone !== undefined && zone !== timezone ? (
        <ActionButton label={t('profile.useDeviceZone')} secondary onPress={() => setTimezone(zone)} />
      ) : null}
      {message === 'profile.saved' ? (
        <Text style={[styles.body, styles.ok]} accessibilityLiveRegion="polite" testID="profile-saved">
          {t(message)}
        </Text>
      ) : message !== null ? (
        <ErrorText>{t(message)}</ErrorText>
      ) : null}
      <ActionButton label={t('profile.save')} busy={busy} onPress={onSave} />
      <ActionButton label={t('profile.signOut')} secondary disabled={busy} onPress={() => void signOut()} />
    </>
  );
}

export default function ProfileScreen() {
  const { t } = useTranslation();
  const me = useSession((s) => s.me);
  const loadMe = useSession((s) => s.loadMe);
  const [failed, setFailed] = useState(false);

  useEffect(() => {
    if (me !== null) return;
    let live = true;
    void loadMe().then((o) => {
      if (live) setFailed(!o.ok);
    });
    return () => {
      live = false;
    };
  }, [me, loadMe]);

  return (
    <Screen title={t('profile.title')}>
      {me !== null ? (
        <ProfileForm me={me} />
      ) : failed ? (
        <>
          <ErrorText>{t('profile.error.load')}</ErrorText>
          <ActionButton
            label={t('auth.retry')}
            onPress={() => {
              setFailed(false);
              void loadMe().then((o) => setFailed(!o.ok));
            }}
          />
        </>
      ) : (
        <View style={styles.row} accessible accessibilityRole="progressbar" accessibilityLabel={t('profile.loading')}>
          <ActivityIndicator color={theme.color.inkSoft} />
          <Text style={[styles.body, styles.shrink]}>{t('profile.loading')}</Text>
        </View>
      )}
    </Screen>
  );
}
