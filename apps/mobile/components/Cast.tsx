// The cast: you and your partner side by side, each avatar always paired with its name (DESIGN-SYSTEM 2).
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text, View } from 'react-native';

import { space, themes, type } from '../lib/tokens';
import { MemberAvatar } from './MemberAvatar';
import type { AVATAR } from './metrics';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

type Member = { name: string };
type Props = { you: Member; partner: Member; size?: keyof typeof AVATAR };

export function Cast({ you, partner, size = 'md' }: Props): ReactElement {
  const { t } = useTranslation();
  return (
    <View testID="cast" accessibilityRole="summary" accessibilityLabel={t('cast.label')} style={styles.cast}>
      <View style={styles.member}>
        <MemberAvatar name={you.name} role="you" size={size} />
        <Text style={styles.name}>{you.name}</Text>
      </View>
      <View style={styles.member}>
        <MemberAvatar name={partner.name} role="partner" size={size} />
        <Text style={styles.name}>{partner.name}</Text>
      </View>
    </View>
  );
}

const styles = StyleSheet.create({
  cast: { flexDirection: 'row', alignItems: 'center', gap: space[5] },
  member: { flexDirection: 'row', alignItems: 'center', gap: space[2] },
  name: { fontSize: type.step0, color: c.ink },
});
