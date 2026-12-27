// The plan screen's ticking clock. It reads features/plan/clock.ts at mount and again every TICK_MS, so an open
// screen withdraws Move, Approve and Decline once a slot starts, without waiting for an unrelated re-render
// (round-1 review, RT14). The server still refuses a late request (`slot_started`, `window_closed`); this only
// keeps the screen from offering one for longer than a tick.
import { useEffect, useState } from 'react';

import { nowMs } from './clock';

/** How often the screen re-reads the clock. Slots start on the half hour, so a tick of 15 s is ample. */
export const TICK_MS = 15_000;

/** Milliseconds since the epoch, re-read every TICK_MS while the component is mounted. */
export function useNow(): number {
  const [now, setNow] = useState(() => nowMs());
  useEffect(() => {
    const id = setInterval(() => setNow(nowMs()), TICK_MS);
    return () => clearInterval(id);
  }, []);
  return now;
}
