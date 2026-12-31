// The drift test for the mirrored chat number: CHAT_MESSAGE_MAX_CHARS in rules.ts equals the default in
// services/api/cotraining/settings.py, read as text with `\r\n` folded (the pattern of features/streak/rules.test.ts).
// Also the send rule, and the digit rule and the banned words of UX-SPEC 11 for the chat copy: a number in copy comes
// by interpolation.
import { readFileSync } from 'fs';
import { join } from 'path';

import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import * as rules from './rules';

const SETTINGS = join(__dirname, '..', '..', '..', '..', 'services', 'api', 'cotraining', 'settings.py');
const text = readFileSync(SETTINGS, 'utf8').replace(/\r\n/g, '\n');

function intDefault(name: string): number {
  const m = new RegExp(String.raw`^\s+${name}: int = (\d+)`, 'm').exec(text);
  if (m === null) throw new Error(`settings.py has no int default for ${name}`);
  return Number(m[1]);
}

describe('the mirrored chat number equals the settings.py default', () => {
  it.each([['CHAT_MESSAGE_MAX_CHARS', rules.CHAT_MESSAGE_MAX_CHARS, 'chat_message_max_chars']] as const)(
    '%s (%d) = settings.%s',
    (_name, value, setting) => {
      expect(value).toBe(intDefault(setting));
    },
  );
});

describe('sendableText', () => {
  const max = rules.CHAT_MESSAGE_MAX_CHARS;

  it.each([
    ['empty', ''],
    ['spaces only', '   '],
    ['blank lines only', '\n \n'],
    ['one over the limit', 'x'.repeat(max + 1)],
  ])('refuses %s', (_what, raw) => {
    expect(rules.sendableText(raw)).toBeNull();
  });

  it('accepts a text at the limit', () => {
    expect(rules.sendableText('x'.repeat(max))).toBe('x'.repeat(max));
  });

  it('trims surrounding spaces, and measures the trimmed text', () => {
    expect(rules.sendableText('  Run at seven?  ')).toBe('Run at seven?');
    expect(rules.sendableText(` ${'x'.repeat(max)} `)).toBe('x'.repeat(max));
  });
});

describe('the chat copy', () => {
  function strings(tree: unknown): string[] {
    if (typeof tree === 'string') return [tree];
    return tree !== null && typeof tree === 'object' ? Object.values(tree).flatMap(strings) : [];
  }
  const copy = [da, en].flatMap((c) => strings(c.chat));

  it('is there to check', () => {
    expect(copy.length).toBeGreaterThan(0);
  });

  it('holds no digit outside its placeholders', () => {
    expect(copy.filter((s) => /\d/.test(s.replace(/\{\{[^}]*\}\}/g, '')))).toEqual([]);
  });

  it('uses none of the banned words of UX-SPEC 11', () => {
    const banned = /\b(capture|media|content)\b|medie|indhold/i;
    expect(copy.filter((s) => banned.test(s))).toEqual([]);
  });
});
