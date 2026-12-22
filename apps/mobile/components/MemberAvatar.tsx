// A member's avatar as initials on a token shape: never a photo (the props take no image, source or URL).
// You and your partner differ by shape as well as colour (UX-SPEC 12): you are a circle, your partner a
// rounded square with a partner-colour ring (DESIGN-SYSTEM 3).
import type { ReactElement } from 'react';
import { useTranslation } from 'react-i18next';
import { StyleSheet, Text, View } from 'react-native';

import { edgeSm, radius, themes, type } from '../lib/tokens';
import { AVATAR, ROUND } from './metrics';

// Light theme until a useTheme() hook switches themes (W2 decision 7).
const c = themes.light;

export type MemberRole = 'you' | 'partner';

type Props = { name: string; role: MemberRole; size?: keyof typeof AVATAR };

/** Up to two initials, upper case, from the first letter of the first two words; else the first character. */
export function initials(name: string): string {
  const words = name.trim().split(/[\s\-_]+/).filter(Boolean);
  const letters = words
    .map((w) => [...w].find((ch) => /\p{L}/u.test(ch)))
    .filter((ch): ch is string => ch !== undefined)
    .slice(0, 2);
  if (letters.length > 0) return letters.join('').toUpperCase();
  return [...name.trim()][0] ?? '';
}

const look: Record<MemberRole, { ground: string; ink: string; ring: string; corner: number }> = {
  you: { ground: c.you, ink: c['on-you'], ring: c['you-edge'], corner: ROUND },
  partner: { ground: c['partner-soft'], ink: c.partner, ring: c.partner, corner: radius.chip },
};

export function MemberAvatar({ name, role, size = 'md' }: Props): ReactElement {
  const { t } = useTranslation();
  const l = look[role];
  const side = AVATAR[size];
  return (
    <View
      testID={`avatar-${role}`}
      accessible
      accessibilityRole="image"
      accessibilityLabel={role === 'you' ? t('cast.you') : t('cast.partner', { name })}
      style={[
        styles.avatar,
        { width: side, height: side, borderRadius: l.corner, backgroundColor: l.ground, borderColor: l.ring },
      ]}
    >
      <Text style={[styles.initials, { color: l.ink, fontSize: size === 'sm' ? type.fsLabel : type.step1 }]}>
        {initials(name)}
      </Text>
    </View>
  );
}

const styles = StyleSheet.create({
  avatar: { alignItems: 'center', justifyContent: 'center', borderWidth: edgeSm },
  initials: { fontWeight: '700' },
});
