// The Android notification channels and the iOS notification categories the trigger table needs (WP7, slice
// wp7-push-client). Three channels: `snap-now` (the live session's snap moment, the highest importance the platform
// gives), `reminders` (my own plan, slot, day-end, rescue and verify reminders) and `nudges` (everything my partner
// does). One iOS category per server action, whose one button is that action's label (the same words as the server's
// `push_copy.ACTION_LABELS`, from the catalogue). The sender names them per push (`channelId`, `categoryId`; the
// payload contract in docs/DECISIONS.md, W14b decisions). Installing is idempotent and never throws.
import {
  AndroidImportance,
  setNotificationCategoryAsync,
  setNotificationChannelAsync,
} from 'expo-notifications';
import { Platform } from 'react-native';

import i18n from '../i18n';
import { type ChannelId, PUSH_ACTIONS, type PushAction } from './triggers';

export type ChannelSpec = { id: ChannelId; importance: AndroidImportance; nameKey: string };

export const CHANNELS: readonly ChannelSpec[] = [
  { id: 'snap-now', importance: AndroidImportance.MAX, nameKey: 'push.channel.snapNow' },
  { id: 'reminders', importance: AndroidImportance.HIGH, nameKey: 'push.channel.reminders' },
  { id: 'nudges', importance: AndroidImportance.DEFAULT, nameKey: 'push.channel.nudges' },
];

export type CategorySpec = {
  identifier: PushAction;
  actions: { identifier: PushAction; buttonTitle: string; options: { opensAppToForeground: true } }[];
};

/** The iOS categories in the language the app shows now. */
export function categories(t: (key: string) => string = (key) => i18n.t(key)): CategorySpec[] {
  return PUSH_ACTIONS.map((action) => ({
    identifier: action,
    actions: [{ identifier: action, buttonTitle: t(`push.action.${action}`), options: { opensAppToForeground: true } }],
  }));
}

export type ChannelDeps = {
  os: () => string;
  setChannel: (id: string, channel: { name: string; importance: AndroidImportance }) => Promise<unknown>;
  setCategory: (identifier: string, actions: CategorySpec['actions']) => Promise<unknown>;
  t: (key: string) => string;
};

export const defaultChannelDeps: ChannelDeps = {
  os: () => Platform.OS,
  setChannel: (id, channel) => setNotificationChannelAsync(id, channel),
  setCategory: (identifier, actions) => setNotificationCategoryAsync(identifier, actions),
  t: (key) => i18n.t(key),
};

/** Channels on Android, categories on iOS, nothing on web. A failed call is skipped, never thrown. */
export async function installChannels(deps: ChannelDeps = defaultChannelDeps): Promise<void> {
  const os = deps.os();
  const settle = async (call: () => Promise<unknown>) => {
    try {
      await call();
    } catch {
      // A device that refuses a channel or category still shows the push in its default form.
    }
  };
  if (os === 'android') {
    for (const c of CHANNELS) await settle(() => deps.setChannel(c.id, { name: deps.t(c.nameKey), importance: c.importance }));
  } else if (os === 'ios') {
    for (const c of categories(deps.t)) await settle(() => deps.setCategory(c.identifier, c.actions));
  }
}
