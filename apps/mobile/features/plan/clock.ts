// The plan screen's one wall-clock read. Every rule in week.ts takes `now` as an argument, so a test fixes the
// clock by mocking this module, without fake timers that would also stop TanStack Query.

/** Milliseconds since the epoch, now. */
export function nowMs(): number {
  return Date.now();
}
