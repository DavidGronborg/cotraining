// The capture failure codes (AC-4.8: camera in use, permission revoked and thermal limit are automatic failures that
// fall back to the prompt path; the caller decides that by `code`). One typed error for every failure of the wrapper.
import type { NativeErrorCode } from '../../modules/dual-capture';

export type CaptureErrorCode = NativeErrorCode | 'gap_exceeded';

const CODES: ReadonlySet<string> = new Set<CaptureErrorCode>([
  'not_active',
  'permission_denied',
  'unsupported',
  'busy',
  'thermal',
  'not_open',
  'capture_failed',
  'gap_exceeded',
]);

export class CaptureError extends Error {
  readonly code: CaptureErrorCode;

  constructor(code: CaptureErrorCode, message?: string) {
    super(message ?? code);
    this.name = 'CaptureError';
    this.code = code;
  }
}

/** A known code keeps its code; anything else is `capture_failed`. The message is kept as it came, nothing added. */
export function toCaptureError(e: unknown): CaptureError {
  if (e instanceof CaptureError) return e;
  const code = typeof e === 'object' && e !== null ? (e as { code?: unknown }).code : undefined;
  const message = e instanceof Error ? e.message : undefined;
  if (typeof code === 'string' && CODES.has(code)) return new CaptureError(code as CaptureErrorCode, message);
  return new CaptureError('capture_failed', message);
}
