// The three Android channels and the 13 iOS categories, their labels from the catalogue in both languages and equal to
// the server's ACTION_LABELS (services/api/cotraining/domain/push_copy.py, read as text).
import { readFileSync } from 'fs';
import { join } from 'path';

import { AndroidImportance } from 'expo-notifications';

import { da } from '../i18n/da';
import { en } from '../i18n/en';
import { CHANNELS, type ChannelDeps, categories, installChannels } from './channels';
import { PUSH_ACTIONS } from './triggers';

const PUSH_COPY = join(__dirname, '..', '..', '..', '..', 'services', 'api', 'cotraining', 'domain', 'push_copy.py');

function serverLabels(): Record<string, { en: string; da: string }> {
  const source = readFileSync(PUSH_COPY, 'utf8').replace(/\r\n/g, '\n');
  const rows = source.matchAll(/Action\.(\w+): MappingProxyType\(\{"en": "([^"]+)", "da": "([^"]+)"\}\)/g);
  return Object.fromEntries([...rows].map((m) => [m[1], { en: m[2], da: m[3] }]));
}

function fakeDeps(os: string): ChannelDeps & { setChannel: jest.Mock; setCategory: jest.Mock } {
  return {
    os: () => os,
    setChannel: jest.fn().mockResolvedValue(null),
    setCategory: jest.fn().mockResolvedValue(null),
    t: (key) => `t:${key}`,
  };
}

describe('Android channels', () => {
  it('are snap-now (max), reminders (high) and nudges (default)', () => {
    expect(CHANNELS.map((c) => [c.id, c.importance])).toEqual([
      ['snap-now', AndroidImportance.MAX],
      ['reminders', AndroidImportance.HIGH],
      ['nudges', AndroidImportance.DEFAULT],
    ]);
  });

  it('are installed on Android with names from the catalogue, and no category', async () => {
    const deps = fakeDeps('android');
    await installChannels(deps);
    expect(deps.setChannel.mock.calls).toEqual([
      ['snap-now', { name: 't:push.channel.snapNow', importance: AndroidImportance.MAX }],
      ['reminders', { name: 't:push.channel.reminders', importance: AndroidImportance.HIGH }],
      ['nudges', { name: 't:push.channel.nudges', importance: AndroidImportance.DEFAULT }],
    ]);
    expect(deps.setCategory).not.toHaveBeenCalled();
  });

  it('a refused channel does not stop the others or throw', async () => {
    const deps = fakeDeps('android');
    deps.setChannel.mockRejectedValueOnce(new Error('synthetic'));
    await expect(installChannels(deps)).resolves.toBeUndefined();
    expect(deps.setChannel).toHaveBeenCalledTimes(3);
  });
});

describe('iOS categories', () => {
  it('are one per server action, each with one foreground button', async () => {
    const deps = fakeDeps('ios');
    await installChannels(deps);
    expect(deps.setCategory).toHaveBeenCalledTimes(13);
    expect(deps.setCategory.mock.calls.map((c) => c[0])).toEqual([...PUSH_ACTIONS]);
    for (const [identifier, actions] of deps.setCategory.mock.calls) {
      expect(actions).toEqual([
        { identifier, buttonTitle: `t:push.action.${identifier}`, options: { opensAppToForeground: true } },
      ]);
    }
    expect(deps.setChannel).not.toHaveBeenCalled();
  });

  it('nothing is installed on web', async () => {
    const deps = fakeDeps('web');
    await installChannels(deps);
    expect(deps.setChannel).not.toHaveBeenCalled();
    expect(deps.setCategory).not.toHaveBeenCalled();
  });
});

describe('labels', () => {
  it('channel names are in both catalogues', () => {
    for (const lang of [da, en]) {
      expect(lang.push.channel.snapNow.length).toBeGreaterThan(0);
      expect(lang.push.channel.reminders.length).toBeGreaterThan(0);
      expect(lang.push.channel.nudges.length).toBeGreaterThan(0);
    }
  });

  it('button labels equal the server ACTION_LABELS in da and en', () => {
    const server = serverLabels();
    expect(Object.keys(server)).toEqual([...PUSH_ACTIONS]);
    for (const action of PUSH_ACTIONS) {
      expect(da.push.action[action]).toBe(server[action].da);
      expect(en.push.action[action]).toBe(server[action].en);
    }
  });

  it('categories() reads the catalogue through i18n', () => {
    const shown = categories((key) => (key === 'push.action.verify' ? da.push.action.verify : key));
    expect(shown.find((c) => c.identifier === 'verify')?.actions[0].buttonTitle).toBe('Godkend');
  });
});
