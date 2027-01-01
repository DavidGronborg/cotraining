// The one binding to the DualCapture native module. `requireOptionalNativeModule` answers null where the module is not
// linked (jest, web, Expo Go, a build without it), so importing this never throws; `features/capture/` turns null into
// its JS fallback. This is the only file in the repository that names the native module (boundary.test.ts).
import { requireOptionalNativeModule } from 'expo';

import type { DualCaptureNative } from './types';

export const nativeDualCapture: DualCaptureNative | null = requireOptionalNativeModule<DualCaptureNative>('DualCapture');
