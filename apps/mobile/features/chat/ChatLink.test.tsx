// Today's entry to the pair chat: shown with a partner and named for them, absent while I am alone or the pact has
// ended, a link (never a button, AC-8.3) with a 44 pt target.
import { render, screen, userEvent } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';
import { da } from '../../lib/i18n/da';
import { checkEachTest } from '../../lib/testing/a11y';
import { me, member, pact, twoMembers, USER_B } from '../../lib/testing/fixtures';
import { ChatLink } from './ChatLink';

const mockRouter = { push: jest.fn() };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));

beforeEach(() => jest.clearAllMocks());

describe('ChatLink', () => {
  checkEachTest({ header: false });

  it.each(['pending', 'active', 'paused', 'completed'])('with a partner in a %s pact, links to the chat by name', async (status) => {
    await render(<ChatLink pact={pact({ status, members: twoMembers() })} me={me()} />);
    const link = screen.getByRole('link', { name: da.chat.link.replace('{{name}}', 'user-synthetic-b') });
    expect(screen.queryAllByRole('button')).toHaveLength(0);
    await userEvent.setup().press(link);
    expect(mockRouter.push).toHaveBeenCalledWith('/chat');
  });

  it('has a 44 pt target', async () => {
    await render(<ChatLink pact={pact({ status: 'active', members: twoMembers() })} me={me()} />);
    expect(StyleSheet.flatten(screen.getByTestId('today-chat-link').props.style).minHeight).toBeGreaterThanOrEqual(MIN_TARGET);
  });

  it.each([
    ['alone in the pact', pact({ status: 'pending' })],
    ['after the partner left', pact({ status: 'active', members: [member(), member({ user_id: USER_B, left_at: '2027-03-20T10:00:00Z' })] })],
    ['in an ended pact', pact({ status: 'ended', members: twoMembers() })],
  ])('is absent %s', async (_what, p) => {
    await render(<ChatLink pact={p} me={me()} />);
    expect(screen.queryByTestId('today-chat-link')).toBeNull();
  });
});
