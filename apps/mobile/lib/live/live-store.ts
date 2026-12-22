// The live-session state the camera-live indicator reads (AC-4.11, PATTERNS 12: Zustand).
// Synthetic only until the capture slice and the server feed it (D6): it holds no camera, app-state,
// timer or network code, and nothing here reaches a device. Callers set it; the indicator follows.
import { create } from 'zustand';

/** `idle`: no session is live, the indicator is absent. `live`: from live until the session ends. */
export type LiveStatus = 'idle' | 'live';

/** UX-SPEC 7: the indicator's four states while a session is live. */
export type IndicatorState = 'live' | 'ready' | 'capturing' | 'off';

type LiveState = {
  status: LiveStatus;
  indicator: IndicatorState;
  /** A session goes live: the indicator appears in its `live` state. */
  startLive: () => void;
  /** Change the indicator's state; ignored while no session is live. */
  setIndicator: (state: IndicatorState) => void;
  /** The session ends: the indicator goes away. */
  endLive: () => void;
};

const initial = { status: 'idle' as LiveStatus, indicator: 'live' as IndicatorState };

export const useLiveStore = create<LiveState>((set, get) => ({
  ...initial,
  startLive: () => set({ status: 'live', indicator: 'live' }),
  setIndicator: (indicator) => {
    if (get().status !== 'live') return;
    set({ indicator });
  },
  endLive: () => set(initial),
}));
