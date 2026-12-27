import { act, renderHook, waitFor } from '@testing-library/react-native';
import { AccessibilityInfo } from 'react-native';

import { useReduceMotionSetting, useReducedMotion } from './useReducedMotion';

afterEach(() => {
  jest.restoreAllMocks();
});

describe('useReducedMotion', () => {
  it('reads the system setting, follows its change event and unsubscribes on unmount', async () => {
    let listener: ((value: boolean) => void) | undefined;
    const remove = jest.fn();
    jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockResolvedValue(true);
    jest.spyOn(AccessibilityInfo, 'addEventListener').mockImplementation(((event: string, fn: (v: boolean) => void) => {
      if (event === 'reduceMotionChanged') listener = fn;
      return { remove };
    }) as unknown as typeof AccessibilityInfo.addEventListener);

    const { result, unmount } = await renderHook(() => useReducedMotion());
    await waitFor(() => expect(result.current).toBe(true));

    await act(async () => {
      listener?.(false);
    });
    expect(result.current).toBe(false);

    await unmount();
    expect(remove).toHaveBeenCalledTimes(1);
  });
});

describe('useReduceMotionSetting', () => {
  it('is null until the system answers, then its value, then follows the change event', async () => {
    let listener: ((value: boolean) => void) | undefined;
    let answer: ((value: boolean) => void) | undefined;
    jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockImplementation(
      () => new Promise<boolean>((resolve) => (answer = resolve)),
    );
    jest.spyOn(AccessibilityInfo, 'addEventListener').mockImplementation(((event: string, fn: (v: boolean) => void) => {
      if (event === 'reduceMotionChanged') listener = fn;
      return { remove: jest.fn() };
    }) as unknown as typeof AccessibilityInfo.addEventListener);

    const { result } = await renderHook(() => useReduceMotionSetting());
    expect(result.current).toBeNull();

    await act(async () => {
      answer?.(true);
    });
    expect(result.current).toBe(true);

    await act(async () => {
      listener?.(false);
    });
    expect(result.current).toBe(false);
  });

  it('leaves useReducedMotion false while the setting is unknown', async () => {
    jest.spyOn(AccessibilityInfo, 'isReduceMotionEnabled').mockImplementation(() => new Promise<boolean>(() => {}));
    const { result } = await renderHook(() => useReducedMotion());
    expect(result.current).toBe(false);
  });
});
