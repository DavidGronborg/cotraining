// The five permission states, and that only askPermission shows the system prompt.
import { Linking } from 'react-native';

import { type PermissionDeps, askPermission, classify, openSystemSettings, readPermission } from './permission';

function fakeDeps(answer: unknown, over: Partial<PermissionDeps> = {}): PermissionDeps & { get: jest.Mock; request: jest.Mock } {
  return {
    os: () => 'ios',
    built: () => true,
    get: jest.fn().mockResolvedValue(answer),
    request: jest.fn().mockResolvedValue(answer),
    ...over,
  } as PermissionDeps & { get: jest.Mock; request: jest.Mock };
}

describe('classify', () => {
  it.each([
    [{ status: 'granted', granted: true, canAskAgain: true }, 'granted'],
    [{ status: 'undetermined', granted: false, canAskAgain: true }, 'undetermined'],
    [{ status: 'denied', granted: false, canAskAgain: true }, 'denied'],
    [{ status: 'denied', granted: false, canAskAgain: false }, 'blocked'],
    [undefined, 'unsupported'],
    [null, 'unsupported'],
    [{}, 'unsupported'],
    [{ status: 'later' }, 'unsupported'],
  ])('%p is %s', (answer, state) => {
    expect(classify(answer as never)).toBe(state);
  });
});

describe('readPermission', () => {
  it('reads and never asks', async () => {
    const deps = fakeDeps({ status: 'undetermined', granted: false, canAskAgain: true });
    await expect(readPermission(deps)).resolves.toBe('undetermined');
    expect(deps.get).toHaveBeenCalledTimes(1);
    expect(deps.request).not.toHaveBeenCalled();
  });

  it('is unsupported on web, without the push build flag, or when the module throws', async () => {
    await expect(readPermission(fakeDeps({ status: 'granted' }, { os: () => 'web' }))).resolves.toBe('unsupported');
    await expect(readPermission(fakeDeps({ status: 'granted' }, { built: () => false }))).resolves.toBe('unsupported');
    const failing = fakeDeps(null);
    failing.get.mockRejectedValue(new Error('synthetic'));
    await expect(readPermission(failing)).resolves.toBe('unsupported');
  });
});

describe('askPermission', () => {
  it('shows the system prompt and reads its answer', async () => {
    const deps = fakeDeps({ status: 'granted', granted: true, canAskAgain: true });
    await expect(askPermission(deps)).resolves.toBe('granted');
    expect(deps.request).toHaveBeenCalledTimes(1);
  });

  it('asks nothing where push cannot work', async () => {
    const deps = fakeDeps({ status: 'granted' }, { built: () => false });
    await expect(askPermission(deps)).resolves.toBe('unsupported');
    expect(deps.request).not.toHaveBeenCalled();
  });

  it('a refusal for good is blocked', async () => {
    await expect(askPermission(fakeDeps({ status: 'denied', canAskAgain: false }))).resolves.toBe('blocked');
  });
});

describe('openSystemSettings', () => {
  it('opens the app page in the system settings and never throws', async () => {
    const spy = jest.spyOn(Linking, 'openSettings').mockRejectedValueOnce(new Error('synthetic'));
    await expect(openSystemSettings()).resolves.toBeUndefined();
    expect(spy).toHaveBeenCalledTimes(1);
    spy.mockRestore();
  });
});
