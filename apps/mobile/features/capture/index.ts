// features/capture: the only door to modules/dual-capture (ADR-0004, T17). Import camera capture from here.
export type {
  CameraPermissionState,
  CaptureCapability,
  CaptureMode,
  CapturePair,
} from '../../modules/dual-capture';
export { CaptureError, type CaptureErrorCode } from './errors';
export {
  DEFAULT_CAPTURE_TIMEOUT_MS,
  DEFAULT_MAX_GAP_MS,
  type DualCapture,
  type DualCaptureOptions,
  createAppDualCapture,
  createDualCapture,
  dualCapture,
  fallbackDualCapture,
} from './dual-capture';
