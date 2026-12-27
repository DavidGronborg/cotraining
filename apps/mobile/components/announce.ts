// A screen's own spoken announcements on iOS (AC-8.7; docs/DECISIONS.md W8 decisions, slice wp8-a11y-pass-1). iOS has
// no live region, so a line that appears after an action (saved, sent, started, an error) is silent there unless it
// is announced; Android speaks it through the line's own accessibilityLiveRegion and needs nothing here. Mirrors
// LiveAnnouncer's Platform gate. It never speaks the camera state: LiveAnnouncer is that state's only announcer.
// The message is the caller's, already translated: this file holds no copy.
import { useEffect, useRef } from 'react';
import { AccessibilityInfo, Platform } from 'react-native';

/** Speak `message` now, on iOS only; an empty message says nothing. */
export function announce(message: string): void {
  if (Platform.OS !== 'ios' || message.trim().length === 0) return;
  AccessibilityInfo.announceForAccessibility(message);
}

/**
 * Speak `message` each time it changes to a new non-empty value. With `skipInitial` (the default) the value of the
 * first render is never spoken, so a screen that mounts already showing a line stays quiet; pass `skipInitial: false`
 * for an element that mounts only when its words appear (`ErrorText`).
 */
export function useAnnounce(message: string | null | undefined, { skipInitial = true }: { skipInitial?: boolean } = {}): void {
  const first = useRef(true);
  const last = useRef<string | null>(null);
  useEffect(() => {
    const value = message ?? null;
    const initial = first.current;
    first.current = false;
    if (value === last.current) return;
    last.current = value;
    if (value === null || (initial && skipInitial)) return;
    announce(value);
  }, [message, skipInitial]);
}
