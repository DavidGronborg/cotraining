// The few controls the sign-in and profile screens share. Every style value comes from lib/theme, and
// only the text/background pairs it already uses (tokens.contrast.test.ts covers them).
// Accessibility (AC-8.7, UX-SPEC 12; slice wp8-a11y-pass-1): every control here is at least MIN_TARGET (44 pt) high,
// the button, chip, checkbox row, input and inline text link by `minHeight` (a link's words stay one line of underlined
// text, centred in its 44 pt box). `hitSlop` is never relied on for the floor: React Native clips it to the parent's
// bounds and gives an overlapping sibling the touch (W8 decisions 2, 3). `Field`'s visible label is hidden from the reader
// because the input carries the same words; an `ErrorText` is announced on iOS when it appears and sits in an
// assertive live region on Android.
import { type Href, Link } from 'expo-router';
import type { ReactNode } from 'react';
import { ActivityIndicator, Pressable, StyleSheet, Text, TextInput, type TextInputProps, View } from 'react-native';

import { useAnnounce } from '../../components/announce';
import { MIN_TARGET } from '../../components/metrics';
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
      style={styles.checkRow}
    >
      <View style={[styles.box, checked && styles.boxChecked]} />
      <Text style={[styles.body, styles.shrink]}>{label}</Text>
    </Pressable>
  );
}

export function Field({ label, ...input }: { label: string } & TextInputProps) {
  return (
    <View style={styles.block}>
      {/* The input's own label says the same words: the reader reads them once, on the input. */}
      <View accessibilityElementsHidden importantForAccessibility="no-hide-descendants">
        <Text style={styles.label}>{label}</Text>
      </View>
      <TextInput accessibilityLabel={label} style={styles.input} {...input} />
    </View>
  );
}

/** An error line. It mounts when the error appears, so it is spoken then (iOS) and read by its live region (Android).
 * Only a plain string child is spoken on iOS (every call site passes a `t()` string); any other child is read by the
 * live region alone. The same text is not spoken twice while the line stays mounted (W8 decision 1). */
export function ErrorText({ children }: { children: ReactNode }) {
  useAnnounce(typeof children === 'string' ? children : null, { skipInitial: false });
  return (
    <Text style={[styles.body, styles.error]} accessibilityRole="alert" accessibilityLiveRegion="assertive">
      {children}
    </Text>
  );
}

/** An inline link: a line of underlined text in a box of at least MIN_TARGET (`styles.linkTarget`). */
export function TextLink({ href, label, testID }: { href: Href; label: string; testID?: string }) {
  return (
    <Link href={href} asChild>
      <Pressable accessibilityRole="link" accessibilityLabel={label} style={styles.linkTarget} testID={testID}>
        <Text style={styles.link}>{label}</Text>
      </Pressable>
    </Link>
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
  row: { flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: theme.space.s },
  checkRow: { flexDirection: 'row', alignItems: 'center', gap: theme.space.s, minHeight: MIN_TARGET },
  block: { gap: theme.space.s },
  /** A text beside a mark in a row: it wraps at large text sizes instead of running off the screen. */
  shrink: { flexShrink: 1 },
  button: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'center',
    gap: theme.space.s,
    backgroundColor: theme.color.ink,
    paddingVertical: theme.space.m,
    paddingHorizontal: theme.space.l,
    borderRadius: theme.radius,
    minHeight: MIN_TARGET,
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
    minHeight: MIN_TARGET,
  },
  chip: {
    paddingVertical: theme.space.s,
    paddingHorizontal: theme.space.m,
    borderRadius: theme.radius,
    borderWidth: 1,
    borderColor: theme.color.inkSoft,
    minHeight: MIN_TARGET,
    minWidth: MIN_TARGET,
    alignItems: 'center',
    justifyContent: 'center',
  },
  chipSelected: { backgroundColor: theme.color.ink, borderColor: theme.color.ink },
  chipSelectedText: { color: theme.color.onSolid },
  link: { fontSize: theme.font.label, color: theme.color.ink, textDecorationLine: 'underline' },
  /** The touch box around an inline link or a link row: 44 pt high, its words centred, its look unchanged. */
  linkTarget: { minHeight: MIN_TARGET, justifyContent: 'center' },
});
