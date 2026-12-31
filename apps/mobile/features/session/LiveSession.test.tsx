// Screen 9 alone: the pill's store is live and `off` after mount (no camera is armed in this slice), the time, big, and
// "of about" the planned length, the strip says only "Snaps will appear here", and End waits for the minimum.
import { act, render, screen, userEvent } from '@testing-library/react-native';

import '../../lib/i18n';
import { da } from '../../lib/i18n/da';
import { useLiveStore } from '../../lib/live/live-store';
import { checkEachTest } from '../../lib/testing/a11y';
import { session } from '../../lib/testing/fixtures';
import { SESSION_MIN_MINUTES } from '../checkin/rules';
import { LiveSession } from './LiveSession';

const SLOT = '2027-03-23T07:00:00Z';
const MINUTE = 60_000;
const live = session({ status: 'live', check_in_mode: 'camera', started_at: SLOT });

afterEach(async () => {
  await act(async () => useLiveStore.getState().endLive());
});

describe('the live session (screen 9)', () => {
  checkEachTest({ header: false });
  it('starts the store and sets the indicator off: the pill never claims an armed camera', async () => {
    await render(<LiveSession session={live} plannedMinutes={45} now={Date.parse(SLOT)} onEnd={jest.fn()} />);
    expect(useLiveStore.getState()).toEqual(expect.objectContaining({ status: 'live', indicator: 'off' }));
    expect(screen.getByText(da.session.live.cameraOff)).toBeTruthy();
  });

  it('shows the minutes so far and of about the planned length, and the strip says only where snaps appear', async () => {
    await render(<LiveSession session={live} plannedMinutes={45} now={Date.parse(SLOT) + 25 * MINUTE} onEnd={jest.fn()} />);
    expect(screen.getByText(da.session.live.elapsed.replace('{{minutes}}', '25'))).toBeTruthy();
    expect(screen.getByText(da.session.live.of.replace('{{minutes}}', '45'))).toBeTruthy();
    expect(screen.getByText(da.session.live.strip)).toBeTruthy();
  });

  it('a session opened already live shows no planned length', async () => {
    await render(<LiveSession session={live} plannedMinutes={null} now={Date.parse(SLOT)} onEnd={jest.fn()} />);
    expect(screen.queryByText(da.session.live.of.replace('{{minutes}}', '45'))).toBeNull();
  });

  it('End is disabled below the minimum and sends from it', async () => {
    const onEnd = jest.fn();
    const below = Date.parse(SLOT) + (SESSION_MIN_MINUTES - 1) * MINUTE;
    const { rerender } = await render(<LiveSession session={live} plannedMinutes={45} now={below} onEnd={onEnd} />);
    expect(screen.getByTestId('session-live-ends-unlock')).toBeTruthy();
    await userEvent.setup().press(screen.getByTestId('session-live-end'));
    expect(onEnd).not.toHaveBeenCalled();
    await rerender(<LiveSession session={live} plannedMinutes={45} now={below + MINUTE} onEnd={onEnd} />);
    expect(screen.queryByTestId('session-live-ends-unlock')).toBeNull();
    await userEvent.setup().press(screen.getByTestId('session-live-end'));
    expect(onEnd).toHaveBeenCalledTimes(1);
  });
});
