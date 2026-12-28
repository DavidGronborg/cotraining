// The recap link: present only for a closed week, a 44 pt link to /recap/<week_start>. Since wp8-a11y-pass-2 the helper
// checks each test's end state (a component: no header asked).
import '../../lib/i18n';

import { render, screen, userEvent } from '@testing-library/react-native';
import { StyleSheet } from 'react-native';

import { MIN_TARGET } from '../../components/metrics';
import { da } from '../../lib/i18n/da';
import { checkEachTest } from '../../lib/testing/a11y';
import { week } from '../../lib/testing/fixtures';
import { RecapLink } from './RecapLink';

const mockRouter = { push: jest.fn(), replace: jest.fn(), back: jest.fn(), canGoBack: jest.fn(() => false) };
jest.mock('expo-router', () => ({ useRouter: () => mockRouter }));

beforeEach(() => jest.clearAllMocks());

describe('RecapLink', () => {
  checkEachTest({ header: false });

  it.each(['succeeded', 'failed'])('a %s week names the link by its visible words, as a link', async (status) => {
    await render(<RecapLink week={week({ week_start: '2027-03-15', status })} />);
    const link = screen.getByTestId('recap-link');
    expect(link.props.accessibilityRole).toBe('link');
    expect(link.props.accessibilityLabel).toBe(da.recap.link);
    expect(screen.getByText(da.recap.link)).toBeTruthy();
  });

  it.each(['succeeded', 'failed'])('links a %s week to its recap', async (status) => {
    await render(<RecapLink week={week({ week_start: '2027-03-15', status })} />);
    const link = screen.getByRole('link', { name: da.recap.link });
    expect(StyleSheet.flatten(link.props.style).minHeight).toBeGreaterThanOrEqual(MIN_TARGET);
    await userEvent.setup().press(link);
    expect(mockRouter.push).toHaveBeenCalledWith('/recap/2027-03-15');
  });

  it.each(['planning', 'locked'])('renders nothing for a %s week', async (status) => {
    await render(<RecapLink week={week({ status })} />);
    expect(screen.queryByTestId('recap-link')).toBeNull();
  });

  it('renders nothing without a week', async () => {
    await render(<RecapLink />);
    expect(screen.queryByTestId('recap-link')).toBeNull();
  });
});
