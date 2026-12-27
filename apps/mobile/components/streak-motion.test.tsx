import { act, renderHook } from '@testing-library/react-native';
import { AccessibilityInfo, Animated } from 'react-native';

import { STREAK_STATES, type StreakState } from './PactBand';
import { useStreakMotion } from './streak-motion';

type Spies = { timing: jest.SpyInstance; loop: jest.SpyInstance; spring: jest.SpyInstance; stop: jest.Mock };

let listener: ((value: boolean) => void) | undefined;

/** Mocks the system setting (`undefined` = never answers) and spies on every Animated builder. */
function setup(reduced: boolean | undefined): Spies {
  listener = undefined;
  jest
    .spyOn(AccessibilityInfo, 'isReduceMotionEnabled')
    .mockImplementation(() =>
      reduced === undefined ? new Promise<boolean>(() => {}) : Promise.resolve(reduced),
    );
  jest.spyOn(AccessibilityInfo, 'addEventListener').mockImplementation(((event: string, fn: (v: boolean) => void) => {
    if (event === 'reduceMotionChanged') listener = fn;
    return { remove: jest.fn() };
  }) as unknown as typeof AccessibilityInfo.addEventListener);
  const stop = jest.fn();
  const fake = (): Animated.CompositeAnimation => ({ start: jest.fn(), stop, reset: jest.fn() });
  return {
    timing: jest.spyOn(Animated, 'timing').mockImplementation(fake),
    loop: jest.spyOn(Animated, 'loop').mockImplementation(fake),
    spring: jest.spyOn(Animated, 'spring').mockImplementation(fake),
    stop,
  };
}

async function mount(state: StreakState) {
  const hook = await renderHook(({ s }: { s: StreakState }) => useStreakMotion(s), { initialProps: { s: state } });
  await act(async () => {});
  return hook;
}

const calls = (s: Spies) => s.timing.mock.calls.length + s.loop.mock.calls.length + s.spring.mock.calls.length;

afterEach(() => {
  jest.restoreAllMocks();
});

describe('useStreakMotion with Reduce Motion on (AC-8.9)', () => {
  it.each(STREAK_STATES)('runs no animation from %s, nor on any change to another state', async (from) => {
    const spies = setup(true);
    const { result, rerender } = await mount(from);
    expect(result.current).toEqual({});
    for (const to of STREAK_STATES) {
      await rerender({ s: to });
      await rerender({ s: from });
    }
    expect(calls(spies)).toBe(0);
  });

  it('runs no animation while the setting is unknown', async () => {
    const spies = setup(undefined);
    for (const state of ['at_risk', 'milestone'] as const) {
      const { result, unmount } = await mount(state);
      expect(result.current).toEqual({});
      await unmount();
    }
    expect(calls(spies)).toBe(0);
  });

  it('stops the pulse when Reduce Motion is switched on mid-loop', async () => {
    const spies = setup(false);
    const { result } = await mount('at_risk');
    expect(spies.loop).toHaveBeenCalledTimes(1);
    await act(async () => {
      listener?.(true);
    });
    expect(spies.stop).toHaveBeenCalled();
    expect(result.current).toEqual({});
    expect(spies.loop).toHaveBeenCalledTimes(1);
  });
});

describe('useStreakMotion with Reduce Motion off (E8-7)', () => {
  it('pulses the at-risk ring in a loop and stops it on unmount', async () => {
    const spies = setup(false);
    const { result, unmount } = await mount('at_risk');
    expect(spies.loop).toHaveBeenCalledTimes(1);
    expect(result.current.ring).toBeDefined();
    await unmount();
    expect(spies.stop).toHaveBeenCalled();
  });

  it('springs the milestone halo in once per entry', async () => {
    const spies = setup(false);
    const { rerender } = await mount('milestone');
    expect(spies.timing).toHaveBeenCalledTimes(1);
    await rerender({ s: 'milestone' });
    expect(spies.timing).toHaveBeenCalledTimes(1);
    await rerender({ s: 'building' });
    const afterLeaving = spies.timing.mock.calls.length;
    await rerender({ s: 'milestone' });
    // Re-entry: the band's fade and the halo's spring once more.
    expect(spies.timing.mock.calls.length).toBe(afterLeaving + 2);
    expect(spies.loop).not.toHaveBeenCalled();
  });

  it('fades the band in on a state change, and runs nothing on a first mount in building, rescued or lost', async () => {
    const spies = setup(false);
    for (const state of ['building', 'rescued', 'lost'] as const) {
      const { unmount } = await mount(state);
      await unmount();
    }
    expect(calls(spies)).toBe(0);
    const { result, rerender } = await mount('building');
    await rerender({ s: 'rescued' });
    expect(spies.timing).toHaveBeenCalledTimes(1);
    expect(result.current.band).toBeDefined();
    await rerender({ s: 'lost' });
    expect(spies.timing).toHaveBeenCalledTimes(2);
  });
});
