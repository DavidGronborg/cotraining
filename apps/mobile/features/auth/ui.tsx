// The few controls the sign-in and profile screens share. Every style value comes from lib/theme, and
// only the text/background pairs it already uses (tokens.contrast.test.ts covers them).
import type { ReactNode } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, TextInput, type TextInputProps, View } from 'react-native';

import { theme } from '../../lib/theme';

/** A primary action. While busy it shows a spinner and keeps its label (UX-SPEC screen 1 loading state). */
export function ActionButton({
  label,
  onPress,
  busy = false,
  disabled = false,
  secondary = false,
  testID,
}: {
  label: string;
  onPress: () => void;
  busy?: boolean;
  disabled?: boolean;
  secondary?: boolean;
  testID?: string;
}) {
  const off = busy || disabled;
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={label}
      accessibilityState={{ disabled: off, busy }}
      disabled={off}
      onPress={onPress}
      testID={testID}
      style={[styles.button, secondary && styles.buttonSecondary, off && styles.buttonOff]}
    >
      {busy ? <ActivityIndicator color={theme.color.inkSoft} /> : null}
      <Text style={[styles.buttonText, secondary && styles.buttonTextSecondary, off && styles.buttonTextOff]}>
        {label}
      </Text>
    </Pressable>
  );
}

export function Checkbox({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <Pressable
      accessibilityRole="checkbox"
      accessibilityLabel={label}
      accessibilityState={{ checked }}
      onPress={() => onChange(!checked)}
      style={styles.row}
    >
      <View style={[styles.box, checked && styles.boxChecked]} />
      <Text style={styles.body}>{label}</Text>
    </Pressable>
  );
}

export function Field({ label, ...input }: { label: string } & TextInputProps) {
  return (
    <View style={styles.block}>
      <Text style={styles.label}>{label}</Text>
      <TextInput accessibilityLabel={label} style={styles.input} {...input} />
    </View>
  );
}

export function ErrorText({ children }: { children: ReactNode }) {
  return (
    <Text style={[styles.body, styles.error]} accessibilityRole="alert">
      {children}
    </Text>
  );
}

export function Screen({ title, children }: { title: string; children: ReactNode }) {
  return (
    <View style={styles.screen}>
      <Text style={styles.title} accessibilityRole="header">
        {title}
      </Text>
      {children}
    </View>
  );
}

export const styles = StyleSheet.create({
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
  error: { color: theme.color.error },
  ok: { color: theme.color.ok },
  row: { flexDirection: 'row', alignItems: 'center', gap: theme.space.s },
  block: { gap: theme.space.s },
  button: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: theme.space.s,
    backgroundColor: theme.color.ink,
    paddingVertical: theme.space.m,
    paddingHorizontal: theme.space.l,
    borderRadius: theme.radius,
  },
  buttonSecondary: {
    backgroundColor: theme.color.ground,
    borderWidth: 1,
    borderColor: theme.color.ink,
  },
  // Disabled or busy: the outline look in the soft ink, a pair the screens already use (label on ground).
  buttonOff: { backgroundColor: theme.color.ground, borderWidth: 1, borderColor: theme.color.inkSoft },
  buttonTextOff: { color: theme.color.inkSoft },
  buttonText: { fontSize: theme.font.body, color: theme.color.onSolid },
  buttonTextSecondary: { color: theme.color.ink },
  box: {
    width: theme.space.l,
    height: theme.space.l,
    borderRadius: theme.radius,
    borderWidth: 1,
    borderColor: theme.color.ink,
  },
  boxChecked: { backgroundColor: theme.color.ink },
  input: {
    fontSize: theme.font.body,
    color: theme.color.ink,
    borderWidth: 1,
    borderColor: theme.color.inkSoft,
    borderRadius: theme.radius,
    paddingVertical: theme.space.s,
    paddingHorizontal: theme.space.m,
  },
  chip: {
    paddingVertical: theme.space.s,
    paddingHorizontal: theme.space.m,
    borderRadius: theme.radius,
    borderWidth: 1,
    borderColor: theme.color.inkSoft,
  },
  chipSelected: { backgroundColor: theme.color.ink, borderColor: theme.color.ink },
  chipSelectedText: { color: theme.color.onSolid },
  link: { fontSize: theme.font.label, color: theme.color.ink, textDecorationLine: 'underline' },
});
