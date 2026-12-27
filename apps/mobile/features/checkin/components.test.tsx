// The shared check-in lines: every verdict state in words (never a blank or a raw key, UX-SPEC 5) and the week's
// progress against the target, in Danish and English.
import { act, render, screen } from '@testing-library/react-native';

import '../../lib/i18n';
import { checkEachTest } from '../../lib/testing/a11y';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { memberPlan, session } from '../../lib/testing/fixtures';
import { VerdictLine } from './VerdictLine';
import { WeekProgress } from './WeekProgress';

const LOCALES = [
  ['da', da],
  ['en', en],
] as const;

async function setLocale(locale: 'da' | 'en') {
  await act(async () => {
    await useLocaleStore.getState().setLocale(locale);
  });
}

afterEach(async () => {
  await setLocale('da');
});

function textOf(testID: string): string {
  const out: string[] = [];
  const walk = (node: unknown): void => {
    if (typeof node === 'string') out.push(node);
    else if (Array.isArray(node)) node.forEach(walk);
    else if (node !== null && typeof node === 'object' && 'children' in node) walk((node as { children: unknown }).children);
  };
  walk(screen.getByTestId(testID).children);
  return out.join(' | ');
}

describe('VerdictLine', () => {
  checkEachTest({ header: false });
  it.each(LOCALES)('says every state in words (%s)', async (locale, c) => {
    await setLocale(locale);
    const cases = [
      [session({ id: 's1', status: 'submitted' }), c.checkin.state.submitted],
      [session({ id: 's2', status: 'verified', verdict_source: 'partner' }), c.checkin.state.approved],
      [session({ id: 's3', status: 'verified', verdict_source: 'auto' }), c.checkin.state.autoApproved],
      [session({ id: 's4', status: 'disputed', dispute_reason: 'synthetic reason' }), c.checkin.state.disputed],
      [session({ id: 's5', status: 'missed', missed_reason: 'below_minimum' }), c.checkin.state.missed],
      [session({ id: 's6', status: 'something_new' }), c.checkin.state.unknown],
      [session({ id: 's7', status: 'verified', verdict_source: null }), c.checkin.state.unknown],
      [session({ id: 's8', status: 'live' }), c.checkin.state.running],
      [session({ id: 's9', status: 'planned' }), c.checkin.state.planned],
    ] as const;
    for (const [s, words] of cases) {
      await render(<VerdictLine session={s} />);
      expect(textOf(`verdict-${s.id}`)).toContain(words);
      expect(textOf(`verdict-${s.id}`)).not.toMatch(/checkin\./);
    }
  });

  it.each(LOCALES)('a disputed session shows its reason, a missed one why (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<VerdictLine session={session({ id: 'd', status: 'disputed', dispute_reason: 'synthetic reason' })} />);
    expect(screen.getByText(c.checkin.disputeReason.replace('{{reason}}', 'synthetic reason'))).toBeTruthy();
    await render(<VerdictLine session={session({ id: 'm', status: 'missed', missed_reason: 'day_ended' })} />);
    expect(screen.getByText(c.checkin.missedReason.day_ended)).toBeTruthy();
    await render(<VerdictLine session={session({ id: 'n', status: 'missed', missed_reason: null })} />);
    expect(screen.getByText(c.checkin.missedReason.other)).toBeTruthy();
  });

  it('names the session when a prefix is given', async () => {
    await render(<VerdictLine session={session({ id: 'p', status: 'submitted' })} prefix="tir. 23 08:00" />);
    expect(screen.getByText(`tir. 23 08:00 · ${da.checkin.state.submitted}`)).toBeTruthy();
  });

  it('reads as one phrase: the state and its reason in one accessible name (slice wp8-a11y-pass-1)', async () => {
    await render(<VerdictLine session={session({ id: 'm', status: 'missed', missed_reason: 'day_ended' })} />);
    const line = screen.getByLabelText(`${da.checkin.state.missed}, ${da.checkin.missedReason.day_ended}`);
    expect(line.props.accessible).toBe(true);
    expect(line.props.accessibilityRole).toBe('text');
  });
});

describe('WeekProgress', () => {
  checkEachTest({ header: false });
  const plan = memberPlan({
    weekly_target: 3,
    sessions: [
      session({ id: 'a', status: 'verified', verdict_source: 'partner' }),
      session({ id: 'b', status: 'submitted' }),
      session({ id: 'c', status: 'planned' }),
    ],
  });

  it.each(LOCALES)('counts verified sessions against the target and the ones waiting (%s)', async (locale, c) => {
    await setLocale(locale);
    await render(<WeekProgress plan={plan} name="user-synthetic-b" />);
    expect(screen.getByText(c.checkin.progress.replace('{{verified}}', '1').replace('{{target}}', '3'))).toBeTruthy();
    expect(screen.getByText(c.checkin.waiting_one.replace('{{count}}', '1'))).toBeTruthy();
    expect(screen.getByText('user-synthetic-b')).toBeTruthy();
  });

  it('reads as one phrase: the name, the count and what waits in one accessible name (slice wp8-a11y-pass-1)', async () => {
    await render(<WeekProgress plan={plan} name="user-synthetic-b" />);
    const progress = da.checkin.progress.replace('{{verified}}', '1').replace('{{target}}', '3');
    const waiting = da.checkin.waiting_one.replace('{{count}}', '1');
    expect(screen.getByLabelText(`user-synthetic-b, ${progress}, ${waiting}`).props.accessible).toBe(true);
  });

  it('shows no waiting line when nothing waits, and words without a target', async () => {
    await render(<WeekProgress plan={memberPlan({ weekly_target: null, sessions: [] })} />);
    expect(screen.getByText(da.checkin.progressNoTarget.replace('{{verified}}', '0'))).toBeTruthy();
    expect(screen.queryByText(/venter på en vurdering/)).toBeNull();
  });
});
