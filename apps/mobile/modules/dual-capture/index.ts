// The DualCapture module (ADR-0004). Imported only from features/capture/ (T17; features/capture/boundary.test.ts).
export type {
  CameraPermissionState,
  CaptureCapability,
  CaptureMode,
  CapturePair,
  DualCaptureNative,
  NativeErrorCode,
} from './src/types';
export { nativeDualCapture } from './src/native';
