// Screen 14 alone: sending, couldn't send with Retry, and sent with the minutes and a key to Today; the live store ends
// once the session is sent, and not before. No snap or missed count is shown.
import { act, render, screen, userEvent } from '@testing-library/react-native';

import '../../lib/i18n';
import { da } from '../../lib/i18n/da';
import { useLiveStore } from '../../lib/live/live-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { EndSend } from './EndSend';

const mockReplace = jest.fn();
jest.mock('expo-router', () => ({ useRouter: () => ({ push: jest.fn(), replace: mockReplace, back: jest.fn() }) }));

beforeEach(() => {
  jest.clearAllMocks();
  useLiveStore.getState().startLive();
});

afterEach(async () => {
  await act(async () => useLiveStore.getState().endLive());
});

describe('end and send (screen 14)', () => {
  checkEachTest({ header: false });
  it('while sending says so and keeps the session live', async () => {
    await render(<EndSend state="sending" minutes={null} onRetry={jest.fn()} />);
    expect(screen.getByText(da.session.end.sending)).toBeTruthy();
    expect(useLiveStore.getState().status).toBe('live');
  });

  it("couldn't send offers Retry", async () => {
    const onRetry = jest.fn();
    await render(<EndSend state="error" minutes={null} onRetry={onRetry} />);
    expect(screen.getByText(da.session.end.error)).toBeTruthy();
    await userEvent.setup().press(screen.getByTestId('session-end-retry'));
    expect(onRetry).toHaveBeenCalledTimes(1);
    expect(useLiveStore.getState().status).toBe('live');
  });

  it('sent shows the minutes, ends the live store and leads to Today', async () => {
    await render(<EndSend state="sent" minutes={42} onRetry={jest.fn()} />);
    expect(screen.getByText(da.session.end.sent)).toBeTruthy();
    expect(screen.getByText(da.session.end.minutes.replace('{{minutes}}', '42'))).toBeTruthy();
    expect(useLiveStore.getState().status).toBe('idle');
    await userEvent.setup().press(screen.getByTestId('session-end-today'));
    expect(mockReplace).toHaveBeenCalledWith('/');
  });
});
