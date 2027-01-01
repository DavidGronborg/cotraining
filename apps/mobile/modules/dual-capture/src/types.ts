// The DualCapture native module's contract (ADR-0004; W16b, slice wp4-dual-capture-module): eight functions, the
// seven the app calls and `discard`, which only the wrapper calls. Types only: the Swift and
// Kotlin modules implement it, `native.ts` binds it, and `features/capture/` is the only door to it (T17).

/**
 * What the device can do at most: both cameras at once, one after the other, or no dual capture at all (TECH-SPEC:306).
 * An upper bound (review round 3, RT48): `open` may settle on sequential (iOS, when the multi-cam hardware or pressure
 * cost is over budget), so `CapturePair.mode` is what a pair records and is authoritative (AC-4.9).
 */
export type CaptureCapability = 'simultaneous' | 'sequential' | 'none';

/** How a pair was actually taken; a snap records it as `capture_mode` (AC-4.9). */
export type CaptureMode = 'simultaneous' | 'sequential';

/** The camera permission, named as `features/session/permission.ts` names it. */
export type CameraPermissionState = 'granted' | 'undetermined' | 'blocked';

/**
 * One front and back pair. `front` and `back` are `file://` URIs in the app cache directory. `gapMs` is measured from
 * the first saved photo to the second, so in sequential mode it includes the swap (iOS) or rebind (Android) (RT49); 0
 * when simultaneous. The wrapper holds this figure against `dual_capture_max_gap_ms`.
 */
export type CapturePair = { front: string; back: string; mode: CaptureMode; gapMs: number };

/** The codes a native rejection carries (AC-4.8's automatic failures among them). */
export type NativeErrorCode =
  | 'not_active'
  | 'permission_denied'
  | 'unsupported'
  | 'busy'
  | 'thermal'
  | 'not_open'
  | 'capture_failed';

export interface DualCaptureNative {
  capability(): Promise<CaptureCapability>;
  open(options: { preview: boolean }): Promise<void>;
  setPreview(on: boolean): Promise<void>;
  capture(): Promise<CapturePair>;
  close(): Promise<void>;
  /**
   * Deletes photos this module wrote (W16b review round 2, F-M5). The wrapper calls it for a pair it refuses; the
   * native side deletes only files directly inside its own cache directory and ignores any other URI.
   */
  discard(uris: string[]): Promise<void>;
  permissionStatus(): Promise<CameraPermissionState>;
  requestPermission(): Promise<CameraPermissionState>;
}
