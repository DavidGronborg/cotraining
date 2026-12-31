// The client's trigger and action lists match the server's (services/api/cotraining/domain/push_copy.py, read as text,
// never edited from here), and every trigger goes to exactly one channel.
import { readFileSync } from 'fs';
import { join } from 'path';

import { PUSH_ACTIONS, TRIGGER_ACTION, TRIGGER_KINDS, categoryForKind, channelForKind } from './triggers';

const PUSH_COPY = join(__dirname, '..', '..', '..', '..', 'services', 'api', 'cotraining', 'domain', 'push_copy.py');
const source = readFileSync(PUSH_COPY, 'utf8').replace(/\r\n/g, '\n');

function enumValues(name: string): string[] {
  const body = new RegExp(`class ${name}\\(StrEnum\\):\\n([\\s\\S]*?)\\n\\n\\n`).exec(source)?.[1] ?? '';
  return [...body.matchAll(/^ {4}(\w+) = "(\w+)"/gm)].map((m) => m[2]);
}

describe('the server trigger table, mirrored', () => {
  it('reads the server file', () => {
    expect(enumValues('Trigger').length).toBeGreaterThan(0);
  });

  it('has the server triggers, in order', () => {
    expect(TRIGGER_KINDS).toEqual(enumValues('Trigger'));
  });

  it('has the server actions, in order', () => {
    expect([...PUSH_ACTIONS]).toEqual(enumValues('Action'));
  });

  it('gives each trigger the action of the server catalogue', () => {
    const pairs = Object.fromEntries(
      [...source.matchAll(/Trigger\.(\w+): TriggerCopy\(\n\s+Action\.(\w+),/g)].map((m) => [m[1], m[2]]),
    );
    expect(Object.keys(pairs)).toHaveLength(20);
    expect(TRIGGER_ACTION).toEqual(pairs);
  });
});

describe('channels and categories per trigger', () => {
  it('puts snap_now alone on the snap-now channel', () => {
    expect(TRIGGER_KINDS.filter((k) => channelForKind(k) === 'snap-now')).toEqual(['snap_now']);
  });

  it('puts the self reminders on reminders and the rest on nudges', () => {
    expect(TRIGGER_KINDS.filter((k) => channelForKind(k) === 'reminders')).toEqual([
      'plan_not_set',
      'slot_starting',
      'verification_pending',
      'day_ending',
      'rescue_expiring',
    ]);
    expect(channelForKind('session_finished')).toBe('nudges');
    expect(channelForKind('chat_message')).toBe('nudges');
  });

  it('sends an unknown kind to nudges with no category', () => {
    expect(channelForKind('comment')).toBe('nudges');
    expect(channelForKind(undefined)).toBe('nudges');
    expect(categoryForKind('comment')).toBeUndefined();
  });

  it('names the category after the trigger action', () => {
    for (const kind of TRIGGER_KINDS) expect(categoryForKind(kind)).toBe(TRIGGER_ACTION[kind]);
  });
});
