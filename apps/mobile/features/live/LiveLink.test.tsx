// Today's entry to screen 15: shown with a partner in an active pact and named for them, absent while I am alone, after
// the partner left, or in a pact that is not active; a link (never a button, AC-8.3) with a 44 pt target.
import { render, screen, userEvent } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';
import { da } from '../../lib/i18n/da';
import { checkEachTest } from '../../lib/testing/a11y';
import { me, member, pact, twoMembers, USER_B } from '../../lib/testing/fixtures';
import { LiveLink } from './LiveLink';

const mockRouter = { push: jest.fn() };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));

beforeEach(() => jest.clearAllMocks());

describe('LiveLink', () => {
  checkEachTest({ header: false });

  it('with a partner in an active pact, links to the partner live view by name', async () => {
    await render(<LiveLink pact={pact({ status: 'active', members: twoMembers() })} me={me()} />);
    const link = screen.getByRole('link', { name: da.live.link.replace('{{name}}', 'user-synthetic-b') });
    expect(screen.queryAllByRole('button')).toHaveLength(0);
    await userEvent.setup().press(link);
    expect(mockRouter.push).toHaveBeenCalledWith('/partner');
  });

  it('has a 44 pt target', async () => {
    await render(<LiveLink pact={pact({ status: 'active', members: twoMembers() })} me={me()} />);
    expect(StyleSheet.flatten(screen.getByTestId('today-live-link').props.style).minHeight).toBeGreaterThanOrEqual(MIN_TARGET);
  });

  it.each([
    ['alone in the pact', pact({ status: 'active' })],
    ['after the partner left', pact({ status: 'active', members: [member(), member({ user_id: USER_B, left_at: '2027-03-20T10:00:00Z' })] })],
    ['in a pending pact', pact({ status: 'pending', members: twoMembers() })],
    ['in a paused pact', pact({ status: 'paused', members: twoMembers() })],
    ['in a completed pact', pact({ status: 'completed', members: twoMembers() })],
    ['in an ended pact', pact({ status: 'ended', members: twoMembers() })],
  ])('is absent %s', async (_what, p) => {
    await render(<LiveLink pact={p} me={me()} />);
    expect(screen.queryByTestId('today-live-link')).toBeNull();
  });
});
