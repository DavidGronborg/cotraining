import { act, renderHook, waitFor } from '@testing-library/react-native';
import { AccessibilityInfo } from 'react-native';

import { useReducedMotion } from './useReducedMotion';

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
