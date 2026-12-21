// The W1a home screen: the API's health, and a da/en switch. Every string through t(),
// every style value from lib/theme, the base URL from lib/api/config.
import { useQuery } from '@tanstack/react-query';
import { useTranslation } from 'react-i18next';
import { ActivityIndicator, Pressable, StyleSheet, Text, View } from 'react-native';

import { apiBaseUrl } from '../../lib/api/config';
import { getHealth } from '../../lib/api/health';
import { LOCALES } from '../../lib/i18n';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { theme } from '../../lib/theme';

function HealthStatus() {
  const { t } = useTranslation();
  const health = useQuery({
    queryKey: ['health'],
    queryFn: () => getHealth(apiBaseUrl()),
  });

  if (health.isPending) {
    return (
      <View style={styles.row}>
        <ActivityIndicator color={theme.color.inkSoft} />
        <Text style={styles.body}>{t('home.health.loading')}</Text>
      </View>
    );
  }
  if (health.isError) {
    return (
      <View style={styles.block}>
        <Text style={[styles.body, styles.error]} accessibilityRole="alert">
          {t('home.health.error')}
        </Text>
        <Pressable
          accessibilityRole="button"
          onPress={() => void health.refetch()}
          style={styles.button}
        >
          <Text style={styles.buttonText}>{t('home.health.retry')}</Text>
        </Pressable>
      </View>
    );
  }
  return <Text style={[styles.body, styles.ok]}>{t('home.health.ok')}</Text>;
}

function LanguageSwitch() {
  const { t } = useTranslation();
  const locale = useLocaleStore((s) => s.locale);
  const setLocale = useLocaleStore((s) => s.setLocale);

  return (
    <View style={styles.block}>
      <Text style={styles.label}>{t('home.language.label')}</Text>
      <View style={styles.row}>
        {LOCALES.map((l) => (
          <Pressable
            key={l}
            accessibilityRole="button"
            accessibilityState={{ selected: l === locale }}
            onPress={() => void setLocale(l)}
            style={[styles.chip, l === locale && styles.chipSelected]}
          >
            <Text style={[styles.label, l === locale && styles.chipSelectedText]}>
              {t(`home.language.${l}`)}
            </Text>
          </Pressable>
        ))}
      </View>
    </View>
  );
}

export default function HomeScreen() {
  const { t } = useTranslation();
  return (
    <View style={styles.screen}>
      <Text style={styles.title} accessibilityRole="header">
        {t('home.title')}
      </Text>
      <HealthStatus />
      <LanguageSwitch />
    </View>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: theme.color.ground,
    padding: theme.space.l,
    gap: theme.space.l,
    justifyContent: 'center',
  },
  title: { fontSize: theme.font.title, fontWeight: '700', color: theme.color.ink },
  body: { fontSize: theme.font.body, color: theme.color.ink },
  label: { fontSize: theme.font.label, color: theme.color.inkSoft },
  ok: { color: theme.color.ok },
  error: { color: theme.color.error },
  row: { flexDirection: 'row', alignItems: 'center', gap: theme.space.s },
  block: { gap: theme.space.s },
  button: {
    alignSelf: 'flex-start',
    backgroundColor: theme.color.ink,
    paddingVertical: theme.space.s,
    paddingHorizontal: theme.space.m,
    borderRadius: theme.radius,
  },
  buttonText: { fontSize: theme.font.label, color: theme.color.onSolid },
  chip: {
    paddingVertical: theme.space.s,
    paddingHorizontal: theme.space.m,
    borderRadius: theme.radius,
    borderWidth: 1,
    borderColor: theme.color.inkSoft,
  },
  chipSelected: { backgroundColor: theme.color.ink, borderColor: theme.color.ink },
  chipSelectedText: { color: theme.color.onSolid },
});
