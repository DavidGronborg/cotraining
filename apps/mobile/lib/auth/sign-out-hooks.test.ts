// The before-sign-out hooks: run, errors swallowed, never longer than the timeout, removable.
import { onBeforeSignOut, runBeforeSignOut } from './sign-out-hooks';

const removals: (() => void)[] = [];
function add(hook: () => unknown) {
  const remove = onBeforeSignOut(hook);
  removals.push(remove);
  return remove;
}

afterEach(() => {
  removals.splice(0).forEach((r) => r());
  jest.useRealTimers();
});

describe('runBeforeSignOut', () => {
  it('resolves at once with no hook', async () => {
    await expect(runBeforeSignOut()).resolves.toBeUndefined();
  });

  it('runs every hook and waits for it', async () => {
    const done: string[] = [];
    add(async () => {
      await Promise.resolve();
      done.push('a');
    });
    add(() => {
      done.push('b');
    });
    await runBeforeSignOut();
    expect(done.sort()).toEqual(['a', 'b']);
  });

  it('a rejecting hook does not stop the others or throw', async () => {
    const done: string[] = [];
    add(async () => {
      throw new Error('synthetic');
    });
    add(async () => {
      done.push('b');
    });
    await expect(runBeforeSignOut()).resolves.toBeUndefined();
    expect(done).toEqual(['b']);
  });

  it('a hook that never settles is left behind after the timeout', async () => {
    jest.useFakeTimers();
    add(() => new Promise(() => {}));
    let finished = false;
    const running = runBeforeSignOut(3000).then(() => {
      finished = true;
    });
    await jest.advanceTimersByTimeAsync(2999);
    expect(finished).toBe(false);
    await jest.advanceTimersByTimeAsync(1);
    await running;
    expect(finished).toBe(true);
  });

  it('a second call while a run is in flight joins it, so a hook runs once', async () => {
    let release: () => void = () => undefined;
    const hook = jest.fn(() => new Promise<void>((r) => (release = r)));
    add(hook);
    const first = runBeforeSignOut();
    const second = runBeforeSignOut();
    release();
    await Promise.all([first, second]);
    expect(hook).toHaveBeenCalledTimes(1);
    await runBeforeSignOut();
    expect(hook).toHaveBeenCalledTimes(2);
  });

  it('a removed hook no longer runs', async () => {
    const hook = jest.fn();
    const remove = add(hook);
    remove();
    await runBeforeSignOut();
    expect(hook).not.toHaveBeenCalled();
  });
});
