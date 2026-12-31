// Screen 7's consent sheet alone: the six rows in reading order with their numbers and the partner's name by
// interpolation, the one checkbox that enables Start session and is unticked on every mount, the busy Start, a refusal
// line, and the decliner's way to pause the pact. Labels, roles and 44 pt targets on every state (checkEachTest).
import { act, render, screen, userEvent } from '@testing-library/react-native';

import '../../lib/i18n';
import { da } from '../../lib/i18n/da';
import { en } from '../../lib/i18n/en';
import { useLocaleStore } from '../../lib/i18n/locale-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { MEDIA_RETENTION_DAYS } from '../pact/rules';
import { ConsentSheet } from './ConsentSheet';

const mockPush = jest.fn();
jest.mock('expo-router', () => {
  // eslint-disable-next-line @typescript-eslint/no-require-imports
  const { cloneElement } = require('react');
  return { Link: ({ children, href }: { children: never; href: string }) => cloneElement(children, { href, onPress: () => mockPush(href) }) };
});

const PARTNER = 'user-synthetic-b';

function sheet(over: Partial<Parameters<typeof ConsentSheet>[0]> = {}) {
  const props = { partnerName: PARTNER, busy: false, error: null, onStart: jest.fn(), onBack: jest.fn(), ...over };
  return { props, view: render(<ConsentSheet {...props} />) };
}

afterEach(async () => {
  await act(async () => {
    await useLocaleStore.getState().setLocale('da');
  });
});

describe('the consent sheet (UX-SPEC 6)', () => {
  checkEachTest({ header: false });
  it.each([
    ['da', da],
    ['en', en],
  ] as const)('states the six rows in order with the partner and the retention days (%s)', async (locale, c) => {
    await act(async () => {
      await useLocaleStore.getState().setLocale(locale);
    });
    await sheet().view;
    const rows = ['row1', 'row2', 'row3', 'row4', 'row5', 'row6'] as const;
    const shown = rows.map((r) => screen.getByTestId(`session-consent-${r}`).props.children);
    expect(shown).toEqual([
      c.session.consent.row1,
      c.session.consent.row2,
      c.session.consent.row3.replace('{{partner}}', PARTNER),
      c.session.consent.row4.replace('{{days}}', String(MEDIA_RETENTION_DAYS)),
      c.session.consent.row5,
      c.session.consent.row6,
    ]);
  });

  it('Start session is disabled until the box is ticked, then sends', async () => {
    const { props, view } = sheet();
    await view;
    const user = userEvent.setup();
    await user.press(screen.getByTestId('session-consent-start'));
    expect(props.onStart).not.toHaveBeenCalled();
    await user.press(screen.getByRole('checkbox', { name: da.session.consent.agree }));
    await user.press(screen.getByTestId('session-consent-start'));
    expect(props.onStart).toHaveBeenCalledTimes(1);
    expect(props.onStart).toHaveBeenCalledWith('da');
  });

  it('sends the language the box was ticked in, and a switch after the tick unticks it (F-m8)', async () => {
    const { props, view } = sheet();
    await view;
    const user = userEvent.setup();
    await user.press(screen.getByRole('checkbox'));
    await act(async () => {
      await useLocaleStore.getState().setLocale('en');
    });
    expect(screen.getByRole('checkbox').props.accessibilityState).toEqual({ checked: false });
    await user.press(screen.getByTestId('session-consent-start'));
    expect(props.onStart).not.toHaveBeenCalled();
    await user.press(screen.getByRole('checkbox', { name: en.session.consent.agree }));
    await user.press(screen.getByTestId('session-consent-start'));
    expect(props.onStart).toHaveBeenCalledWith('en');
  });

  it('is unticked on every mount', async () => {
    const first = sheet();
    await first.view;
    await userEvent.setup().press(screen.getByRole('checkbox'));
    expect(screen.getByRole('checkbox').props.accessibilityState).toEqual({ checked: true });
    await act(async () => {
      (await first.view).unmount();
    });
    await sheet().view;
    expect(screen.getByRole('checkbox').props.accessibilityState).toEqual({ checked: false });
  });

  it('shows the spinner while the Start is on its way, and a refusal line', async () => {
    await sheet({ busy: true, error: da.session.refusal.start }).view;
    expect(screen.getByTestId('session-consent-start').props.accessibilityState).toMatchObject({ busy: true });
    expect(screen.getByText(da.session.refusal.start)).toBeTruthy();
  });

  it('a decliner reads what declining means and may pause the pact', async () => {
    await sheet().view;
    expect(screen.getByText(da.session.consent.decline)).toBeTruthy();
    await userEvent.setup().press(screen.getByTestId('session-pause-pact'));
    expect(mockPush).toHaveBeenCalledWith('/pact');
  });
});
