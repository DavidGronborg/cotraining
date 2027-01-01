// The DualCapture wrapper against a hand-written fake native module (native code cannot run in jest), and the JS
// fallback. Synthetic file URIs only; no image is read or written.
import type { CapturePair, DualCaptureNative, NativeErrorCode } from '../../modules/dual-capture';

import {
  CaptureError,
  DEFAULT_CAPTURE_TIMEOUT_MS,
  DEFAULT_MAX_GAP_MS,
  createAppDualCapture,
  createDualCapture,
  dualCapture,
  fallbackDualCapture,
} from './index';
import { bindNative } from './dual-capture';

const FRONT = 'file:///cache/synthetic-front.jpg';
const BACK = 'file:///cache/synthetic-back.jpg';

function pair(over: Partial<CapturePair> = {}): CapturePair {
  return { front: FRONT, back: BACK, mode: 'simultaneous', gapMs: 0, ...over };
}

function fake(over: Partial<Record<keyof DualCaptureNative, jest.Mock>> = {}) {
  const native = {
    capability: jest.fn(async () => 'simultaneous'),
    open: jest.fn(async () => {}),
    setPreview: jest.fn(async () => {}),
    capture: jest.fn(async () => pair()),
    close: jest.fn(async () => {}),
    discard: jest.fn(async () => {}),
    permissionStatus: jest.fn(async () => 'granted'),
    requestPermission: jest.fn(async () => 'granted'),
    ...over,
  };
  return native as typeof native & DualCaptureNative;
}

function coded(code: string): Error & { code: string } {
  return Object.assign(new Error(`synthetic ${code}`), { code });
}

async function rejection(p: Promise<unknown>): Promise<CaptureError> {
  try {
    await p;
  } catch (e) {
    expect(e).toBeInstanceOf(CaptureError);
    return e as CaptureError;
  }
  throw new Error('expected a rejection');
}

async function opened(native: DualCaptureNative, maxGapMs?: number, captureTimeoutMs?: number) {
  const dc = createDualCapture(native, {
    ...(maxGapMs === undefined ? {} : { maxGapMs }),
    ...(captureTimeoutMs === undefined ? {} : { captureTimeoutMs }),
  });
  await dc.open({ preview: false });
  return dc;
}

describe('capability', () => {
  it.each(['simultaneous', 'sequential', 'none'] as const)('passes %s through', async (value) => {
    const dc = createDualCapture(fake({ capability: jest.fn(async () => value) }));
    await expect(dc.capability()).resolves.toBe(value);
  });
});

describe('capture', () => {
  it('returns a simultaneous pair as it is', async () => {
    const dc = await opened(fake());
    await expect(dc.capture()).resolves.toEqual(pair());
  });

  it('returns a sequential pair at exactly the default limit', async () => {
    expect(DEFAULT_MAX_GAP_MS).toBe(1500);
    const dc = await opened(fake({ capture: jest.fn(async () => pair({ mode: 'sequential', gapMs: 1500 })) }));
    await expect(dc.capture()).resolves.toEqual(pair({ mode: 'sequential', gapMs: 1500 }));
  });

  it('never returns a sequential pair over the limit: gap_exceeded', async () => {
    const dc = await opened(fake({ capture: jest.fn(async () => pair({ mode: 'sequential', gapMs: 1501 })) }));
    expect((await rejection(dc.capture())).code).toBe('gap_exceeded');
  });

  it('honours a custom maxGapMs', async () => {
    const native = fake({ capture: jest.fn(async () => pair({ mode: 'sequential', gapMs: 900 })) });
    const strict = await opened(native, 800);
    expect((await rejection(strict.capture())).code).toBe('gap_exceeded');
    const loose = await opened(native, 900);
    await expect(loose.capture()).resolves.toEqual(pair({ mode: 'sequential', gapMs: 900 }));
  });

  it.each([
    ['an unknown mode', { mode: 'burst' }],
    ['an empty front', { front: '' }],
    ['an empty back', { back: '' }],
    ['a missing gap', { gapMs: undefined }],
    ['a negative gap', { gapMs: -1 }],
  ])('rejects %s as capture_failed', async (_label, over) => {
    const dc = await opened(fake({ capture: jest.fn(async () => ({ ...pair(), ...over })) }));
    expect((await rejection(dc.capture())).code).toBe('capture_failed');
  });

  it('rejects a null result as capture_failed', async () => {
    const dc = await opened(fake({ capture: jest.fn(async () => null) }));
    expect((await rejection(dc.capture())).code).toBe('capture_failed');
  });

  it('before open is not_open, and native capture is not called', async () => {
    const native = fake();
    const dc = createDualCapture(native);
    expect((await rejection(dc.capture())).code).toBe('not_open');
    expect(native.capture).not.toHaveBeenCalled();
  });

  it('never overlaps two captures', async () => {
    const order: string[] = [];
    let n = 0;
    const native = fake({
      capture: jest.fn(async () => {
        const id = ++n;
        order.push(`start ${id}`);
        await new Promise((r) => setImmediate(r));
        order.push(`end ${id}`);
        return pair();
      }),
    });
    const dc = await opened(native);
    await Promise.all([dc.capture(), dc.capture()]);
    expect(order).toEqual(['start 1', 'end 1', 'start 2', 'end 2']);
  });

  it('keeps the chain going after a failed call', async () => {
    const capture = jest
      .fn()
      .mockRejectedValueOnce(coded('busy'))
      .mockResolvedValueOnce(pair());
    const dc = await opened(fake({ capture }));
    const [first, second] = await Promise.allSettled([dc.capture(), dc.capture()]);
    expect(first.status).toBe('rejected');
    expect(second).toEqual({ status: 'fulfilled', value: pair() });
  });

  it('follows the native side closing: not_open from native closes the wrapper too', async () => {
    const capture = jest.fn().mockRejectedValueOnce(coded('not_open'));
    const dc = await opened(fake({ capture }));
    expect((await rejection(dc.capture())).code).toBe('not_open');
    expect((await rejection(dc.capture())).code).toBe('not_open');
    expect(capture).toHaveBeenCalledTimes(1);
  });
});

describe('refused pairs leave no file behind (review round 2, F-M5)', () => {
  it('a gap_exceeded pair is discarded before the rejection', async () => {
    const native = fake({ capture: jest.fn(async () => pair({ mode: 'sequential', gapMs: 1501 })) });
    const dc = await opened(native);
    expect((await rejection(dc.capture())).code).toBe('gap_exceeded');
    expect(native.discard).toHaveBeenCalledTimes(1);
    expect(native.discard).toHaveBeenCalledWith([FRONT, BACK]);
  });

  it('a malformed pair discards whichever URIs it carries', async () => {
    const native = fake({ capture: jest.fn(async () => ({ ...pair(), back: '', mode: 'burst' })) });
    const dc = await opened(native);
    expect((await rejection(dc.capture())).code).toBe('capture_failed');
    expect(native.discard).toHaveBeenCalledWith([FRONT]);
  });

  it('an answer with no URI calls no discard', async () => {
    const native = fake({ capture: jest.fn(async () => null) });
    const dc = await opened(native);
    expect((await rejection(dc.capture())).code).toBe('capture_failed');
    expect(native.discard).not.toHaveBeenCalled();
  });

  it('a failing discard never hides the real error', async () => {
    const native = fake({
      capture: jest.fn(async () => pair({ mode: 'sequential', gapMs: 5000 })),
      discard: jest.fn(async () => Promise.reject(coded('capture_failed'))),
    });
    const dc = await opened(native);
    expect((await rejection(dc.capture())).code).toBe('gap_exceeded');
  });

  it('an accepted pair is never discarded', async () => {
    const native = fake();
    const dc = await opened(native);
    await dc.capture();
    expect(native.discard).not.toHaveBeenCalled();
  });

  it('discard is not part of what the app calls', () => {
    expect('discard' in createDualCapture(fake())).toBe(false);
    expect('discard' in fallbackDualCapture).toBe(false);
  });
});

describe('a native capture that never settles (review round 2, F-M2)', () => {
  beforeEach(() => jest.useFakeTimers());
  afterEach(() => jest.useRealTimers());

  it('is capture_failed after the default bound, closes, and lets every later call run', async () => {
    expect(DEFAULT_CAPTURE_TIMEOUT_MS).toBe(10_000);
    const native = fake({ capture: jest.fn(() => new Promise<CapturePair>(() => {})) });
    const dc = await opened(native);
    const stuck = rejection(dc.capture());
    await jest.advanceTimersByTimeAsync(DEFAULT_CAPTURE_TIMEOUT_MS - 1);
    expect(native.close).not.toHaveBeenCalled();
    await jest.advanceTimersByTimeAsync(1);
    const error = await stuck;
    expect(error.code).toBe('capture_failed');
    expect(native.close).toHaveBeenCalledTimes(1);
    await expect(dc.capability()).resolves.toBe('simultaneous');
    expect((await rejection(dc.capture())).code).toBe('not_open');
    expect(native.capture).toHaveBeenCalledTimes(1);
    await dc.close();
    expect(native.close).toHaveBeenCalledTimes(2);
  });

  it('honours a custom captureTimeoutMs and discards a pair that arrives late', async () => {
    let answer: (p: CapturePair) => void = () => {};
    const native = fake({ capture: jest.fn(() => new Promise<CapturePair>((r) => (answer = r))) });
    const dc = await opened(native, undefined, 3000);
    const stuck = rejection(dc.capture());
    await jest.advanceTimersByTimeAsync(3000);
    expect((await stuck).code).toBe('capture_failed');
    answer(pair());
    await jest.advanceTimersByTimeAsync(0);
    expect(native.discard).toHaveBeenCalledWith([FRONT, BACK]);
  });

  it('a capture that settles in time clears its timer', async () => {
    const dc = await opened(fake());
    await expect(dc.capture()).resolves.toEqual(pair());
    expect(jest.getTimerCount()).toBe(0);
  });
});

describe('error mapping (AC-4.8)', () => {
  const codes: NativeErrorCode[] = [
    'not_active',
    'permission_denied',
    'unsupported',
    'busy',
    'thermal',
    'not_open',
    'capture_failed',
  ];

  it.each(codes)('a native %s keeps its code', async (code) => {
    const dc = await opened(fake({ capture: jest.fn(async () => Promise.reject(coded(code))) }));
    const error = await rejection(dc.capture());
    expect(error.code).toBe(code);
    expect(error.message).toBe(`synthetic ${code}`);
  });

  it.each(codes)('a native %s from open keeps its code', async (code) => {
    const dc = createDualCapture(fake({ open: jest.fn(async () => Promise.reject(coded(code))) }));
    expect((await rejection(dc.open({ preview: false }))).code).toBe(code);
  });

  it.each([
    ['an unknown code', coded('ERR_SOMETHING')],
    ['a plain error', new Error('synthetic')],
    ['a string', 'synthetic'],
    ['undefined', undefined],
  ])('%s is capture_failed', async (_label, thrown) => {
    const dc = await opened(fake({ capture: jest.fn(async () => Promise.reject(thrown)) }));
    expect((await rejection(dc.capture())).code).toBe('capture_failed');
  });
});

describe('open, setPreview and close', () => {
  it('refuses to open a device with capability none, without calling native open', async () => {
    const native = fake({ capability: jest.fn(async () => 'none') });
    const dc = createDualCapture(native);
    expect((await rejection(dc.open({ preview: true }))).code).toBe('unsupported');
    expect(native.open).not.toHaveBeenCalled();
  });

  it('passes the preview option to native open', async () => {
    const native = fake();
    await opened(native);
    expect(native.open).toHaveBeenCalledWith({ preview: false });
  });

  it('setPreview before open is not_open; after open it reaches native', async () => {
    const native = fake();
    const dc = createDualCapture(native);
    expect((await rejection(dc.setPreview(true))).code).toBe('not_open');
    expect(native.setPreview).not.toHaveBeenCalled();
    await dc.open({ preview: false });
    await dc.setPreview(true);
    expect(native.setPreview).toHaveBeenCalledWith(true);
  });

  it('a rejected native open leaves the wrapper closed (F-m5)', async () => {
    const native = fake({ open: jest.fn(async () => Promise.reject(coded('busy'))) });
    const dc = createDualCapture(native);
    expect((await rejection(dc.open({ preview: false }))).code).toBe('busy');
    expect((await rejection(dc.capture())).code).toBe('not_open');
    expect((await rejection(dc.setPreview(true))).code).toBe('not_open');
    expect(native.capture).not.toHaveBeenCalled();
  });

  it('a native not_open from setPreview closes the wrapper too (F-m8)', async () => {
    const native = fake({ setPreview: jest.fn().mockRejectedValueOnce(coded('not_open')) });
    const dc = await opened(native);
    expect((await rejection(dc.setPreview(true))).code).toBe('not_open');
    expect((await rejection(dc.capture())).code).toBe('not_open');
    expect(native.capture).not.toHaveBeenCalled();
  });

  it('a rejected native close rejects typed and still leaves the wrapper closed (F-m3)', async () => {
    const native = fake({ close: jest.fn().mockRejectedValueOnce(coded('capture_failed')) });
    const dc = await opened(native);
    expect((await rejection(dc.close())).code).toBe('capture_failed');
    expect((await rejection(dc.capture())).code).toBe('not_open');
    expect(native.capture).not.toHaveBeenCalled();
  });

  it('close is idempotent and a later capture is not_open', async () => {
    const native = fake();
    const dc = await opened(native);
    await dc.close();
    await dc.close();
    expect(native.close).toHaveBeenCalledTimes(2);
    expect((await rejection(dc.capture())).code).toBe('not_open');
    expect(native.capture).not.toHaveBeenCalled();
  });

  it('answers the permission states as native gives them', async () => {
    const dc = createDualCapture(
      fake({
        permissionStatus: jest.fn(async () => 'blocked'),
        requestPermission: jest.fn(async () => 'undetermined'),
      }),
    );
    await expect(dc.permissionStatus()).resolves.toBe('blocked');
    await expect(dc.requestPermission()).resolves.toBe('undetermined');
  });
});

describe('the JS fallback (no native module)', () => {
  const dc = createDualCapture(null);

  it('is the fallback instance', () => {
    expect(dc).toBe(fallbackDualCapture);
  });

  it('has capability none and never a false blocked', async () => {
    await expect(dc.capability()).resolves.toBe('none');
    await expect(dc.permissionStatus()).resolves.toBe('undetermined');
    await expect(dc.requestPermission()).resolves.toBe('undetermined');
  });

  it('rejects open, setPreview and capture as unsupported; close resolves', async () => {
    expect((await rejection(dc.open({ preview: false }))).code).toBe('unsupported');
    expect((await rejection(dc.setPreview(true))).code).toBe('unsupported');
    expect((await rejection(dc.capture())).code).toBe('unsupported');
    await expect(dc.close()).resolves.toBeUndefined();
  });

  it('is what the app instance is under jest-expo: the import did not throw and capability is none', async () => {
    await expect(dualCapture.capability()).resolves.toBe('none');
    expect(dualCapture).toBe(fallbackDualCapture);
  });
});

describe('createAppDualCapture and bindNative (review round 3, RT32)', () => {
  const late = pair({ mode: 'sequential', gapMs: 2000 });

  it('passes maxGapMs through to the bound module; without it the default 1500 applies', async () => {
    const wide = bindNative(fake({ capture: jest.fn(async () => late) }))({ maxGapMs: 2500 });
    await wide.open({ preview: false });
    await expect(wide.capture()).resolves.toEqual(late);

    const plain = bindNative(fake({ capture: jest.fn(async () => late) }))();
    await plain.open({ preview: false });
    expect((await rejection(plain.capture())).code).toBe('gap_exceeded');
  });

  describe('captureTimeoutMs', () => {
    beforeEach(() => jest.useFakeTimers());
    afterEach(() => jest.useRealTimers());

    it('passes captureTimeoutMs through to the bound module', async () => {
      const native = fake({ capture: jest.fn(() => new Promise<CapturePair>(() => {})) });
      const dc = bindNative(native)({ captureTimeoutMs: 50 });
      await dc.open({ preview: false });
      const stuck = rejection(dc.capture());
      await jest.advanceTimersByTimeAsync(49);
      expect(native.close).not.toHaveBeenCalled();
      await jest.advanceTimersByTimeAsync(1);
      expect((await stuck).code).toBe('capture_failed');
    });
  });

  it('is the fallback over the real module under jest-expo, whatever the options', async () => {
    const dc = createAppDualCapture({ maxGapMs: 5 });
    expect(dc).toBe(fallbackDualCapture);
    await expect(dc.capability()).resolves.toBe('none');
  });
});
