// The typed door to the DualCapture module (ADR-0004; W16b, slice wp4-dual-capture-module). The native side only opens,
// captures, closes and reports facts; the rules live here, where jest tests them against a fake native module:
// - with no native module (jest, web, Expo Go, a simulator build without it) it is the JS fallback: capability `none`,
//   permission `undetermined` (never a false `blocked`), open and capture reject `unsupported`, close resolves;
// - every native failure reaches the caller as a `CaptureError` with a typed code (AC-4.8);
// - `open` is refused without a native call when the device cannot dual-capture; `capture` before `open` is `not_open`;
// - calls run one at a time through one chain, so two captures never overlap;
// - a sequential pair over `maxGapMs` (`dual_capture_max_gap_ms`, default 1500, a server setting) is `gap_exceeded` and
//   is never returned as a pair (AC-4.9); the setting reaches the real module through `createAppDualCapture({ maxGapMs })`,
//   and sequential `gapMs` includes the swap (iOS) or rebind (Android) between the two photos (RT32, RT49);
// - a pair the wrapper refuses (over the gap, malformed) has its photos deleted through native `discard` first, so no
//   file is left that nobody owns (review round 2, F-M5);
// - a native capture that has not settled after `captureTimeoutMs` (default 10000) is `capture_failed`: the wrapper
//   closes itself, asks native to close, and lets the chain move on, so one stuck call never blocks every later one
//   (F-M2); a pair that still arrives after that is discarded. This is the one timer here;
// - no retry, no React, no network, no upload (wp4-capture-lib downscales, re-encodes and uploads).
import {
  type CameraPermissionState,
  type CaptureCapability,
  type CapturePair,
  type DualCaptureNative,
  nativeDualCapture,
} from '../../modules/dual-capture';

import { CaptureError, toCaptureError } from './errors';

/** What the app calls. `discard` stays inside the wrapper: deleting used files is wp4-capture-lib's. */
export type DualCapture = Omit<DualCaptureNative, 'discard'>;

export type DualCaptureOptions = { maxGapMs?: number; captureTimeoutMs?: number };

/** TECH-SPEC:352 `dual_capture_max_gap_ms`. */
export const DEFAULT_MAX_GAP_MS = 1500;

/** How long a native capture may take before the wrapper gives up on it (W16b DECISIONS item 15). */
export const DEFAULT_CAPTURE_TIMEOUT_MS = 10_000;

const MODES: ReadonlySet<string> = new Set(['simultaneous', 'sequential']);

function checkedPair(value: unknown, maxGapMs: number): CapturePair {
  const pair = value as Partial<CapturePair> | null;
  const ok =
    pair !== null &&
    typeof pair === 'object' &&
    typeof pair.front === 'string' &&
    pair.front !== '' &&
    typeof pair.back === 'string' &&
    pair.back !== '' &&
    typeof pair.mode === 'string' &&
    MODES.has(pair.mode) &&
    typeof pair.gapMs === 'number' &&
    Number.isFinite(pair.gapMs) &&
    pair.gapMs >= 0;
  if (!ok) throw new CaptureError('capture_failed', 'The native module answered a malformed pair');
  const checked = pair as CapturePair;
  if (checked.mode === 'sequential' && checked.gapMs > maxGapMs) {
    throw new CaptureError('gap_exceeded', `The two exposures were ${checked.gapMs} ms apart (limit ${maxGapMs} ms)`);
  }
  return { front: checked.front, back: checked.back, mode: checked.mode, gapMs: checked.gapMs };
}

/** The non-empty string URIs a native answer carries, whatever else is wrong with it. */
function urisOf(value: unknown): string[] {
  if (value === null || typeof value !== 'object') return [];
  const { front, back } = value as { front?: unknown; back?: unknown };
  return [front, back].filter((uri): uri is string => typeof uri === 'string' && uri !== '');
}

const unsupported = () => Promise.reject(new CaptureError('unsupported', 'Dual capture is not available here'));

/** The JS fallback: what the app sees where no native module is linked. */
export const fallbackDualCapture: DualCapture = {
  capability: async () => 'none',
  open: unsupported,
  setPreview: unsupported,
  capture: unsupported,
  close: async () => {},
  permissionStatus: async () => 'undetermined',
  requestPermission: async () => 'undetermined',
};

export function createDualCapture(native: DualCaptureNative | null, options: DualCaptureOptions = {}): DualCapture {
  if (native === null) return fallbackDualCapture;
  // A const the hoisted helpers below can use: TypeScript does not carry the null check into a function declaration.
  const impl: DualCaptureNative = native;
  const maxGapMs = options.maxGapMs ?? DEFAULT_MAX_GAP_MS;
  const captureTimeoutMs = options.captureTimeoutMs ?? DEFAULT_CAPTURE_TIMEOUT_MS;
  let chain: Promise<unknown> = Promise.resolve();
  let opened = false;

  // Runs `task` after every earlier call settled, and maps whatever it throws to a CaptureError.
  function serial<T>(task: () => Promise<T>): Promise<T> {
    const run = chain.then(
      () => task(),
      () => task(),
    );
    chain = run.catch(() => undefined);
    return run.catch((e: unknown) => {
      throw toCaptureError(e);
    });
  }

  // Best effort: a discard that fails leaves the file to the OS cache eviction, and never hides the real error.
  async function discard(uris: string[]): Promise<void> {
    if (uris.length === 0) return;
    try {
      await impl.discard(uris);
    } catch {
      // nothing more to do here
    }
  }

  // The native capture, bounded by `captureTimeoutMs`. On the timeout the wrapper closes (native close is asked for but
  // not awaited, since the native side may be the thing that is stuck) and a late pair is discarded.
  function bounded(call: Promise<unknown>): Promise<unknown> {
    return new Promise((resolve, reject) => {
      let late = false;
      const timer = setTimeout(() => {
        late = true;
        opened = false;
        impl.close().catch(() => undefined);
        reject(new CaptureError('capture_failed', `The native capture did not settle within ${captureTimeoutMs} ms`));
      }, captureTimeoutMs);
      call.then(
        (value) => {
          if (late) {
            void discard(urisOf(value));
            return;
          }
          clearTimeout(timer);
          resolve(value);
        },
        (e: unknown) => {
          if (late) return;
          clearTimeout(timer);
          reject(e);
        },
      );
    });
  }

  return {
    capability: () => serial<CaptureCapability>(() => native.capability()),

    open: (opts) =>
      serial(async () => {
        if ((await native.capability()) === 'none') throw new CaptureError('unsupported');
        await native.open({ preview: opts.preview });
        opened = true;
      }),

    setPreview: (on) =>
      serial(async () => {
        if (!opened) throw new CaptureError('not_open');
        try {
          await native.setPreview(on);
        } catch (e) {
          const error = toCaptureError(e);
          if (error.code === 'not_open') opened = false;
          throw error;
        }
      }),

    capture: () =>
      serial(async () => {
        if (!opened) throw new CaptureError('not_open');
        let answer: unknown;
        try {
          answer = await bounded(native.capture());
        } catch (e) {
          const error = toCaptureError(e);
          // The native side closes on background or an interruption; the wrapper follows it.
          if (error.code === 'not_open') opened = false;
          throw error;
        }
        try {
          return checkedPair(answer, maxGapMs);
        } catch (e) {
          await discard(urisOf(answer));
          throw e;
        }
      }),

    // Closed afterwards whatever native answers: a session whose close failed is not one to capture from.
    close: () =>
      serial(async () => {
        try {
          await native.close();
        } finally {
          opened = false;
        }
      }),

    permissionStatus: () => serial<CameraPermissionState>(() => native.permissionStatus()),
    requestPermission: () => serial<CameraPermissionState>(() => native.requestPermission()),
  };
}

/** Binds a native module (or null) to a factory of wrappers; tests bind a fake, the app binds the real module. */
export function bindNative(native: DualCaptureNative | null): (options?: DualCaptureOptions) => DualCapture {
  return (options = {}) => createDualCapture(native, options);
}

/**
 * The app's factory over the real module (review round 3, RT32): the caller that reads the server's
 * `dual_capture_max_gap_ms` (and, if ever needed, a `captureTimeoutMs`) builds its instance here, so the setting reaches
 * the native module instead of the default. `dualCapture` below is the default-options instance.
 */
export const createAppDualCapture: (options?: DualCaptureOptions) => DualCapture = bindNative(nativeDualCapture);

/** The app's instance: the native module where it is linked, else the JS fallback. */
export const dualCapture: DualCapture = createDualCapture(nativeDualCapture);
